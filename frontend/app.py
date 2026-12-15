"""P4 : interface Streamlit de démonstration.

Lancer depuis la racine du dépôt :
    streamlit run frontend/app.py

Configuration par variables d'environnement (hors interface) :
    BIOTRUST_API_URL  adresse de l'API (défaut : http://127.0.0.1:8000)
    BIOTRUST_DEMO=1   API simulée, sans backend ni modèles (scores fictifs)

Les onglets dépendent du compte connecté : sans connexion, seul l'accès aux zones est
proposé (poste d'accès) ; l'enrôleur voit en plus l'enrôlement et la révocation,
l'auditeur le journal d'audit.

Le frontend n'est pas évalué sur son design mais sur sa pertinence fonctionnelle (section 6 du
sujet) : il doit montrer l'enrôlement, l'accès accordé, l'accès refusé (score, rôle, mot de
passe), le rejeu bloqué, le journal d'audit et la révocation.
"""

import os
from pathlib import Path

import pandas as pd
import streamlit as st
from api_client import ZONES_DEMO, ApiClient

# Jeux de données de test générés par tests/fixtures/download.py (exclus de Git).
FIXTURES = Path(__file__).resolve().parents[1] / "tests" / "fixtures"

# Alignés sur backend/app/decision/policy.py (ZONES).
ROLES = ["magasinier", "chimiste", "responsable"]
ZONES = {
    "A": "Zone A — Magasin (visage + mot de passe)",
    "B": "Zone B — Laboratoire (visage + voix)",
}

st.set_page_config(page_title="LaboTrust Bio", page_icon="🔐", layout="centered")

# ---------------------------------------------------------------- configuration
BASE_URL = os.environ.get("BIOTRUST_API_URL", "http://127.0.0.1:8000")
DEMO = os.environ.get("BIOTRUST_DEMO", "0") == "1"

if "client" not in st.session_state:
    st.session_state.client = ApiClient(BASE_URL, DEMO)
client: ApiClient = st.session_state.client

# ---------------------------------------------------------------- barre latérale
with st.sidebar:
    st.subheader("Administration")
    if client.role:
        st.success(f"Connecté : {client.role}")
        if st.button("Se déconnecter", key="logout_btn"):
            client.deconnexion()
            st.session_state.pop("journal", None)
            st.rerun()
    else:
        adm_id = st.text_input("Identifiant", key="adm_id",
                               help="Compte créé avec scripts/creer_admin.py.")
        adm_mdp = st.text_input("Mot de passe", type="password", key="adm_mdp")
        if st.button("Se connecter", key="login_btn", disabled=not (adm_id and adm_mdp)):
            r = client.connexion(adm_id, adm_mdp)
            if r.ok:
                st.rerun()
            else:
                st.error(r.erreur)

    st.divider()
    sante = client.sante()
    if sante.ok:
        st.caption("🟢 API disponible" + (" (simulée)" if DEMO else ""))
    else:
        st.error(sante.erreur)

st.title("🔐 LaboTrust Bio")
st.caption("Contrôle d'accès biométrique")
if DEMO:
    st.info("Mode démo actif : les réponses sont simulées.", icon="🧪")


def afficher_erreur(reponse) -> None:
    st.error(f"Erreur {reponse.statut} : {reponse.erreur}")


def sujets_de_test() -> list[str]:
    """Sujets virtuels disponibles (visage ET voix présents)."""
    if not (FIXTURES / "visage").is_dir() or not (FIXTURES / "voix").is_dir():
        return []
    visages = {p.name for p in (FIXTURES / "visage").iterdir() if p.is_dir()}
    voix = {p.name for p in (FIXTURES / "voix").iterdir() if p.is_dir()}
    return sorted(visages & voix)


def echantillons(sujet: str) -> list[int]:
    numeros = {int(p.stem) for p in (FIXTURES / "visage" / sujet).glob("*.jpg")}
    numeros &= {int(p.stem) for p in (FIXTURES / "voix" / sujet).glob("*.wav")}
    return sorted(numeros)


def capture(cle: str, echantillon_defaut: int,
            avec_voix: bool = True) -> tuple[bytes | None, bytes | None]:
    """Renvoie (visage, voix) depuis le jeu de test ou des fichiers importés.

    avec_voix=False (zone A) : seul le visage est demandé et la voix vaut None ; aucun champ
    audio n'est affiché.

    Pas de capture en direct (caméra, micro) : le prototype ne traite jamais les données
    biométriques réelles des personnes présentes (Privacy by Design, minimisation).
    """
    sujets = sujets_de_test()
    sources = ["Jeu de test", "Fichiers"] if sujets else ["Fichiers"]
    source = st.radio("Source des échantillons", sources, horizontal=True, key=f"{cle}_src")

    if source == "Jeu de test":
        c1, c2 = st.columns(2)
        sujet = c1.selectbox("Sujet de test", sujets, key=f"{cle}_sujet")
        numeros = echantillons(sujet)
        index = numeros.index(echantillon_defaut) if echantillon_defaut in numeros else 0
        numero = c2.selectbox("Échantillon", numeros, index=index, key=f"{cle}_num")
        chemin_visage = FIXTURES / "visage" / sujet / f"{numero}.jpg"
        chemin_voix = FIXTURES / "voix" / sujet / f"{numero}.wav"
        c1, c2 = st.columns([1, 2])
        c1.image(str(chemin_visage), width=120)
        if avec_voix:
            c2.audio(str(chemin_voix))
            st.caption(f"{sujet} : visage LFW + voix LibriSpeech (sujet virtuel), "
                       f"échantillon {numero}. Voir tests/fixtures/sujets.csv.")
            return chemin_visage.read_bytes(), chemin_voix.read_bytes()
        st.caption(f"{sujet} : visage LFW, échantillon {numero}.")
        return chemin_visage.read_bytes(), None

    if not sujets:
        st.caption("Jeu de test absent : lancez `python tests/fixtures/download.py`.")
    photo = st.file_uploader("Photo du visage", type=["jpg", "jpeg", "png"], key=f"{cle}_img")
    audio = None
    if avec_voix:
        audio = st.file_uploader("Enregistrement de la voix (.wav)", type=["wav"],
                                 key=f"{cle}_wav")
    return (photo.getvalue() if photo else None, audio.getvalue() if audio else None)


# Onglets selon le compte connecté (l'onglet Accès joue le rôle du poste d'accès).
noms_onglets = {"enroleur": ["Enrôlement", "Accès"], "auditeur": ["Accès", "Audit"]}
noms = noms_onglets.get(client.role, ["Accès"])
onglets = dict(zip(noms, st.tabs(noms), strict=True))

# ---------------------------------------------------------------- Enrôlement
if "Enrôlement" in onglets:
    with onglets["Enrôlement"]:
        st.subheader("Enrôler un employé")

        visage, voix = capture("enr", echantillon_defaut=1)

        col1, col2 = st.columns(2)
        if st.session_state.get("enr_src") == "Jeu de test":
            # Identité dérivée du sujet virtuel : pseudonyme, jamais le nom réel de la personne LFW.
            sujet = st.session_state["enr_sujet"]
            employe_id = sujet
            nom = sujet.replace("sujet_", "Sujet ")
            col1.text_input("Identifiant employé", value=employe_id, disabled=True,
                            key=f"enr_id_{sujet}")
            col2.text_input("Nom", value=nom, disabled=True, key=f"enr_nom_{sujet}")
        else:
            employe_id = col1.text_input("Identifiant employé", key="enr_id")
            nom = col2.text_input("Nom", key="enr_nom")
        role = st.selectbox("Rôle", ROLES, key="enr_role")
        mot_de_passe = st.text_input("Mot de passe (zone A)", type="password", key="enr_mdp")
        information = st.checkbox("L'employé a été informé (finalité, conservation, droits, "
                                  "méthode alternative)", key="enr_info")

        pret = all([employe_id, nom, mot_de_passe, information, visage, voix,
                    client.role == "enroleur"])
        if st.button("Enrôler", type="primary", disabled=not pret, key="enr_btn"):
            with st.spinner("Extraction des descripteurs..."):
                r = client.enroler(employe_id, nom, role, mot_de_passe, visage, voix)
            if r.ok:
                st.success(f"Employé {employe_id} enrôlé ({role}).")
            else:
                afficher_erreur(r)
        if not pret:
            st.caption("Remplissez tous les champs, cochez l'information "
                       "et fournissez visage + voix.")

        st.divider()
        st.subheader("Révoquer un employé")
        st.caption("Suppression définitive des descripteurs biométriques "
                   "(départ, droit à l'effacement).")
        rev_id = st.text_input("Identifiant employé", key="rev_id")
        confirmation = st.checkbox("Je confirme la suppression définitive", key="rev_conf")
        peut_revoquer = bool(rev_id and confirmation and client.role == "enroleur")
        if st.button("Révoquer", type="secondary", disabled=not peut_revoquer, key="rev_btn"):
            r = client.revoquer(rev_id)
            if r.ok:
                st.success(f"Employé {rev_id} révoqué : descripteurs supprimés.")
            else:
                afficher_erreur(r)

# ---------------------------------------------------------------- Accès
with onglets["Accès"]:
    st.subheader("Demander l'accès à une zone")

    col1, col2 = st.columns(2)
    acc_id = col1.text_input("Identifiant employé", key="acc_id", placeholder="ex. sujet_01")
    zone = col2.selectbox("Zone", list(ZONES), format_func=ZONES.get, key="acc_zone")

    # Champs affichés selon la politique de la zone (copie de decision/policy.py).
    politique = ZONES_DEMO[zone]
    exige_voix = "voix" in politique["poids"]
    exige_mdp = politique["mot_de_passe"]
    facteurs = ["visage", *(["voix"] if exige_voix else []),
                *(["mot de passe"] if exige_mdp else [])]
    st.info(f"Facteurs exigés : {' + '.join(facteurs)} — rôles autorisés : "
            f"{', '.join(sorted(politique['roles']))}", icon="🔐")

    acc_visage, acc_voix = capture("acc", echantillon_defaut=2, avec_voix=exige_voix)
    if sujets_de_test():
        st.caption("Authentique : même sujet que l'identifiant, échantillon 2 à 5. "
                   "Imposteur : choisissez un autre sujet.")
    acc_mdp = None
    if exige_mdp:
        acc_mdp = st.text_input("Mot de passe", type="password", key="acc_mdp")
    pret = bool(acc_id and acc_visage and (acc_voix or not exige_voix)
                and (acc_mdp or not exige_mdp))

    if st.button("Vérifier", type="primary", disabled=not pret, key="acc_btn"):
        ch = client.challenge(acc_id, zone)
        if not ch.ok:
            afficher_erreur(ch)
        else:
            st.session_state.dernier_nonce = ch.donnees["nonce"]
            with st.spinner("Vérification..."):
                r = client.verifier(ch.donnees["nonce"], acc_id, zone, acc_visage, acc_voix,
                                    acc_mdp)
            if not r.ok:
                afficher_erreur(r)
            else:
                d = r.donnees
                if d.get("acces_accorde"):
                    st.success(f"✅ Accès accordé — {ZONES[zone]}")
                else:
                    st.error(f"⛔ Accès refusé ({d.get('motif')})")
                c1, c2, c3 = st.columns(3)
                for col, cle_score, titre in [(c1, "score_visage", "Score visage"),
                                              (c2, "score_voix", "Score voix"),
                                              (c3, "score_fusionne", "Score fusionné")]:
                    if d.get(cle_score) is not None:
                        col.metric(titre, f"{d[cle_score]:.2f}")

    with st.expander("Démonstration : attaque par rejeu"):
        st.caption("Renvoie la dernière requête avec le même nonce : le système doit la refuser.")
        nonce = st.session_state.get("dernier_nonce")
        if st.button("Rejouer la dernière requête", disabled=not (nonce and pret),
                     key="rejeu_btn"):
            r = client.verifier(nonce, acc_id, zone, acc_visage, acc_voix, acc_mdp)
            if r.ok and r.donnees.get("acces_accorde"):
                st.error("⚠️ Rejeu accepté : la protection anti-rejeu ne fonctionne pas.")
            elif r.ok:
                st.warning("Rejeu traité comme une nouvelle tentative (refusée).")
            else:
                st.success(f"Rejeu bloqué ({r.statut}) : {r.erreur}")

# ---------------------------------------------------------------- Audit
if "Audit" in onglets:
    with onglets["Audit"]:
        st.subheader("Journal d'audit")
        st.caption("Événements de connexion, d'enrôlement, de tentative et de révocation.")

        if st.button("Actualiser", key="audit_btn", disabled=client.role != "auditeur"):
            st.session_state.journal = client.journal()

        r = st.session_state.get("journal")
        if r is not None:
            if not r.ok:
                afficher_erreur(r)
            elif r.donnees:
                st.dataframe(pd.DataFrame(r.donnees), width="stretch", hide_index=True)
            else:
                st.caption("Journal vide.")
