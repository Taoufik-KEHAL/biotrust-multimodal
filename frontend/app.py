"""P4 : interface Streamlit de démonstration (3 onglets).

Lancer depuis la racine du dépôt :
    streamlit run frontend/app.py

Le frontend n'est pas évalué sur son design mais sur sa pertinence fonctionnelle (section 6 du
sujet) : il doit montrer l'enrôlement, l'accès accordé, l'accès refusé, la méthode alternative,
le rejeu bloqué et le journal d'audit.
"""

from pathlib import Path

import pandas as pd
import streamlit as st
from api_client import ApiClient

# Jeux de données de test générés par tests/fixtures/download.py (exclus de Git).
FIXTURES = Path(__file__).resolve().parents[1] / "tests" / "fixtures"

ROLES = ["operateur", "technicien", "pharmacien", "securite"]
ZONES = {
    "Z1": "Z1 Bureaux (non biométrique)",
    "Z2": "Z2 Production",
    "Z3": "Z3 Contrôle qualité / R&D",
    "Z4": "Z4 Stock sensible",
}

st.set_page_config(page_title="biotrust-multimodal", page_icon="🔐", layout="centered")

# ---------------------------------------------------------------- configuration
with st.sidebar:
    st.header("Configuration")
    base_url = st.text_input("URL de l'API", "http://127.0.0.1:8000")
    demo = st.toggle("Mode démo (API simulée)", value=True,
                     help="Simule les réponses tant que les routes du backend renvoient 501.")
    jeton = st.text_input("Jeton d'administration (optionnel)", type="password")

    cle = (base_url, demo, jeton)
    if st.session_state.get("cle_client") != cle:
        st.session_state.client = ApiClient(base_url, demo, jeton or None)
        st.session_state.cle_client = cle
    client: ApiClient = st.session_state.client

    sante = client.sante()
    if sante.ok:
        st.success("API disponible" + (" (démo)" if demo else ""))
    else:
        st.error(sante.erreur)

st.title("🔐 Contrôle d'accès biométrique")
st.caption("Laboratoire pharmaceutique — visage + voix")
if demo:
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


def capture(cle: str, echantillon_defaut: int) -> tuple[bytes | None, bytes | None]:
    """Renvoie (visage, voix) depuis le jeu de test ou des fichiers importés.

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
        c2.audio(str(chemin_voix))
        st.caption(f"{sujet} : visage LFW + voix LibriSpeech (sujet virtuel), "
                   f"échantillon {numero}. Voir tests/fixtures/sujets.csv.")
        return chemin_visage.read_bytes(), chemin_voix.read_bytes()

    if not sujets:
        st.caption("Jeu de test absent : lancez `python tests/fixtures/download.py`.")
    photo = st.file_uploader("Photo du visage", type=["jpg", "jpeg", "png"], key=f"{cle}_img")
    audio = st.file_uploader("Enregistrement de la voix (.wav)", type=["wav"], key=f"{cle}_wav")
    return (photo.getvalue() if photo else None, audio.getvalue() if audio else None)


onglet_enrolement, onglet_acces, onglet_audit = st.tabs(["Enrôlement", "Accès", "Audit"])

# ---------------------------------------------------------------- Enrôlement
with onglet_enrolement:
    st.subheader("Enrôler un employé")
    st.caption("Réservé à l'agent d'enrôlement (rôle « securite »). "
               "L'employé a reçu la notice d'information avant l'enrôlement.")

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
    information = st.checkbox("L'employé a été informé (finalité, conservation, droits, "
                              "méthode alternative)", key="enr_info")

    pret = all([employe_id, nom, information, visage, voix])
    if st.button("Enrôler", type="primary", disabled=not pret, key="enr_btn"):
        ch = client.challenge()
        if not ch.ok:
            afficher_erreur(ch)
        else:
            r = client.enroler(ch.donnees["nonce"], employe_id, nom, role, visage, voix)
            if r.ok:
                st.success(f"Employé {employe_id} enrôlé ({role}).")
            else:
                afficher_erreur(r)
    if not pret:
        st.caption("Remplissez tous les champs, cochez l'information et capturez visage + voix.")

# ---------------------------------------------------------------- Accès
with onglet_acces:
    st.subheader("Demander l'accès à une zone")

    col1, col2 = st.columns(2)
    acc_id = col1.text_input("Identifiant employé", key="acc_id", placeholder="ex. sujet_01")
    zone = col2.selectbox("Zone", list(ZONES), format_func=ZONES.get, key="acc_zone")

    methode = st.radio("Méthode", ["Biométrique (visage + voix)",
                                   "Alternative (sans biométrie)"],
                       horizontal=True, key="acc_methode")

    if methode.startswith("Biométrique"):
        acc_visage, acc_voix = capture("acc", echantillon_defaut=2)
        if sujets_de_test():
            st.caption("Authentique : même sujet que l'identifiant, échantillon 2 à 5. "
                       "Imposteur : choisissez un autre sujet.")
        pret = bool(acc_id and acc_visage and acc_voix)

        if st.button("Vérifier", type="primary", disabled=not pret, key="acc_btn"):
            ch = client.challenge()
            if not ch.ok:
                afficher_erreur(ch)
            else:
                st.session_state.dernier_nonce = ch.donnees["nonce"]
                r = client.verifier(ch.donnees["nonce"], acc_id, zone, acc_visage, acc_voix)
                if not r.ok:
                    afficher_erreur(r)
                else:
                    d = r.donnees
                    if d.get("acces_accorde"):
                        st.success(f"✅ Accès accordé — {ZONES[zone]}")
                    else:
                        st.error(f"⛔ {d.get('motif') or 'Accès refusé.'}")
                    if d.get("score_fusionne") is not None:
                        c1, c2, c3 = st.columns(3)
                        c1.metric("Score visage", f"{d['score_visage']:.2f}")
                        c2.metric("Score voix", f"{d['score_voix']:.2f}")
                        c3.metric("Score fusionné", f"{d['score_fusionne']:.2f}")

        with st.expander("Démonstration : attaque par rejeu"):
            st.caption("Renvoie la dernière requête avec le même nonce : "
                       "le système doit la refuser.")
            nonce = st.session_state.get("dernier_nonce")
            if st.button("Rejouer la dernière requête", disabled=not (nonce and pret),
                         key="rejeu_btn"):
                r = client.verifier(nonce, acc_id, zone, acc_visage, acc_voix)
                if r.ok and not r.donnees.get("acces_accorde"):
                    st.success("Rejeu bloqué : la requête a été refusée.")
                elif r.ok:
                    st.error("⚠️ Rejeu accepté : la protection anti-rejeu ne fonctionne pas.")
                else:
                    st.success(f"Rejeu bloqué ({r.statut}) : {r.erreur}")
    else:
        st.caption("Pour les employés qui ne peuvent pas ou ne veulent pas utiliser la biométrie. "
                   "Pour Z3 et Z4, une validation du pharmacien responsable est requise.")
        st.text_input("Mot de passe", type="password", key="alt_mdp")
        st.button("Se connecter", disabled=True, key="alt_btn",
                  help="Route à définir avec P3 (méthode alternative, bcrypt).")
        st.warning("Route de la méthode alternative à définir avec P3.")

# ---------------------------------------------------------------- Audit
with onglet_audit:
    st.subheader("Journal d'audit")
    st.caption("Réservé aux rôles « auditeur » et « securite ». Identifiants pseudonymisés.")

    if st.button("Actualiser", key="audit_btn"):
        st.session_state.journal = client.journal()

    r = st.session_state.get("journal")
    if r is not None:
        if not r.ok:
            afficher_erreur(r)
        elif r.donnees:
            st.dataframe(pd.DataFrame(r.donnees), width="stretch", hide_index=True)
        else:
            st.caption("Journal vide.")

    st.divider()
    st.subheader("Révoquer un employé")
    st.caption("Suppression définitive des descripteurs biométriques "
               "(départ, droit à l'effacement).")
    rev_id = st.text_input("Identifiant employé", key="rev_id")
    confirmation = st.checkbox("Je confirme la suppression définitive", key="rev_conf")
    if st.button("Révoquer", type="secondary", disabled=not (rev_id and confirmation),
                 key="rev_btn"):
        r = client.revoquer(rev_id)
        if r.ok:
            st.success(f"Employé {rev_id} révoqué : descripteurs supprimés.")
        else:
            afficher_erreur(r)
