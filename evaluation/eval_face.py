"""P1 : évaluation du visage, FAR / FRR / EER, courbe ROC et choix du seuil.

Protocole de tests/fixtures/README.md : pour chaque sujet, l'échantillon 1 sert de
référence (enrôlement) ; les échantillons 2 à N donnent les tentatives authentiques ;
comparés aux références des autres sujets, ils donnent les tentatives d'imposteurs.

Lancement (depuis la racine du dépôt, après tests/fixtures/download.py) :

    python evaluation/eval_face.py tests/fixtures/visage
    python evaluation/eval_face.py tests/fixtures/visage --attaque dossier_photos_ecran

Sorties dans --sortie (exclu de Git ; la CI refuse les .png) :
    scores_visage.csv  une ligne par tentative (sujet, échantillon), pour la fusion de P2
    resultats.json     FAR, FRR, EER, seuils recommandés, images rejetées
    roc_visage.png, far_frr_visage.png, scores_hist.png  (si matplotlib est installé)
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "backend"))

from app.biometrics.face import face_modality as visage  # noqa: E402
from app.config import settings  # noqa: E402

EXTENSIONS = {".jpg", ".jpeg", ".png"}


# ---------------------------------------------------------------- données
def charger_gabarits(dossier: Path, controle_qualite: bool = True):
    """{sujet: {échantillon: vecteur}} et la liste des images rejetées avec leur raison."""
    gabarits: dict[str, dict[str, np.ndarray]] = {}
    rejets: list[dict[str, str]] = []
    for sujet in sorted(p for p in dossier.iterdir() if p.is_dir()):
        for image in sorted(p for p in sujet.iterdir() if p.suffix.lower() in EXTENSIONS):
            nom = f"{sujet.name}/{image.name}"
            if controle_qualite:
                qualite = visage.check_quality(image)
                if not qualite.ok:
                    rejets.append({"image": nom, "raison": qualite.raison or ""})
                    continue
            try:
                gabarits.setdefault(sujet.name, {})[image.stem] = visage.extract(image)
            except ValueError as exc:
                rejets.append({"image": nom, "raison": str(exc)})
    return gabarits, rejets


def construire_tentatives(gabarits, reference: str = "1") -> list[dict]:
    """Référence = échantillon 1 de chaque sujet ; tentatives = tous les autres échantillons."""
    refs = {s: e[reference] for s, e in gabarits.items() if reference in e}
    lignes = []
    for sujet, echantillons in gabarits.items():
        for numero, vecteur in echantillons.items():
            if numero == reference:
                continue
            for sujet_ref, ref in refs.items():
                lignes.append({
                    "sujet": sujet, "echantillon": numero, "reference": sujet_ref,
                    "label": int(sujet == sujet_ref), "score": visage.score(ref, vecteur),
                })
    return lignes


# ---------------------------------------------------------------- métriques
def far_frr(authentiques, imposteurs, seuils):
    """FAR(t) = imposteurs acceptés (score >= t) ; FRR(t) = authentiques refusés (score < t)."""
    far = np.array([(imposteurs >= t).mean() for t in seuils])
    frr = np.array([(authentiques < t).mean() for t in seuils])
    return far, frr


def calculer_eer(seuils, far, frr) -> tuple[float, float]:
    """(EER, seuil) au croisement FAR = FRR, avec interpolation linéaire."""
    ecart = far - frr  # décroissant quand le seuil augmente
    idx = np.where(np.diff(np.sign(ecart)) != 0)[0]
    if len(idx) == 0:
        i = int(np.argmin(np.abs(ecart)))
        return float((far[i] + frr[i]) / 2), float(seuils[i])
    i = int(idx[0])
    d0, d1 = ecart[i], ecart[i + 1]
    a = d0 / (d0 - d1) if d0 != d1 else 0.0
    seuil = seuils[i] + a * (seuils[i + 1] - seuils[i])
    eer = far[i] + a * (far[i + 1] - far[i])
    # Classes bien séparées : plusieurs seuils donnent cet EER, on prend le milieu du plateau
    plateau = np.where(np.maximum(far, frr) <= eer + 1e-12)[0]
    if len(plateau) > 1:
        seuil = (seuils[plateau[0]] + seuils[plateau[-1]]) / 2
    return float(eer), float(seuil)


def seuil_pour_far(seuils, far, frr, cible: float):
    """Plus petit seuil tel que FAR <= cible (minimise le FRR à FAR fixé)."""
    ok = np.where(far <= cible)[0]
    i = int(ok[0]) if len(ok) else len(seuils) - 1
    return float(seuils[i]), float(far[i]), float(frr[i])


def evaluer(authentiques, imposteurs, far_cible: float = 0.01):
    authentiques = np.asarray(authentiques, float)
    imposteurs = np.asarray(imposteurs, float)
    seuils = np.linspace(0.0, 1.0, 1001)
    far, frr = far_frr(authentiques, imposteurs, seuils)
    eer, seuil_eer = calculer_eer(seuils, far, frr)
    s_sec, far_sec, frr_sec = seuil_pour_far(seuils, far, frr, far_cible)
    s_cfg = settings.visage_seuil
    far_cfg, frr_cfg = far_frr(authentiques, imposteurs, np.array([s_cfg]))
    resultats = {
        "n_authentiques": int(authentiques.size),
        "n_imposteurs": int(imposteurs.size),
        "eer": eer,
        "seuil_eer": seuil_eer,
        "seuil_securite": {"far_cible": far_cible, "seuil": s_sec, "far": far_sec, "frr": frr_sec},
        "seuil_config": {"seuil": s_cfg, "far": float(far_cfg[0]), "frr": float(frr_cfg[0])},
        "score_moyen_authentiques": float(authentiques.mean()) if authentiques.size else None,
        "score_moyen_imposteurs": float(imposteurs.mean()) if imposteurs.size else None,
    }
    return resultats, (seuils, far, frr)


# ---------------------------------------------------------------- graphiques
def tracer(sortie: Path, authentiques, imposteurs, courbes, res) -> None:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib absent : pas de graphiques (pip install matplotlib)")
        return
    seuils, far, frr = courbes

    fig, ax = plt.subplots(figsize=(5.5, 5))
    ax.plot(far, 1 - frr, lw=2, label="Visage (dlib 128D)")
    ax.plot([0, 1], [0, 1], ls="--", c="grey", lw=1, label="Hasard")
    ax.scatter([res["eer"]], [1 - res["eer"]], c="red", zorder=3, label=f"EER = {res['eer']:.1%}")
    ax.set(xlabel="FAR", ylabel="TAR = 1 - FRR", title="Courbe ROC, visage")
    ax.legend(loc="lower right")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(sortie / "roc_visage.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.5, 4))
    ax.plot(seuils, far, lw=2, label="FAR")
    ax.plot(seuils, frr, lw=2, label="FRR")
    ax.axvline(res["seuil_eer"], c="red", ls="--", lw=1, label=f"Seuil EER {res['seuil_eer']:.3f}")
    ax.set(xlabel="Seuil sur le score", ylabel="Taux", title="FAR et FRR selon le seuil")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(sortie / "far_frr_visage.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.5, 4))
    bins = np.linspace(0, 1, 41)
    ax.hist(imposteurs, bins=bins, alpha=0.6, density=True, label="Imposteurs")
    ax.hist(authentiques, bins=bins, alpha=0.6, density=True, label="Authentiques")
    ax.axvline(res["seuil_eer"], c="red", ls="--", lw=1, label="Seuil EER")
    ax.set(xlabel="Score", ylabel="Densité", title="Distribution des scores visage")
    ax.legend()
    fig.tight_layout()
    fig.savefig(sortie / "scores_hist.png", dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------- attaque par photo
def test_attaque(dossier: Path, gabarits, seuil: float) -> dict:
    """Compare des photos d'écran ou de papier à la référence du même sujet (pas de vivant)."""
    attaques, rejets = charger_gabarits(dossier)
    scores = [
        visage.score(gabarits[s]["1"], v)
        for s, echantillons in attaques.items() if "1" in gabarits.get(s, {})
        for v in echantillons.values()
    ]
    scores = np.asarray(scores, float)
    return {
        "n_photos": sum(len(e) for e in attaques.values()),
        "n_rejetees_qualite": len(rejets),
        "seuil": seuil,
        "taux_acceptation": float((scores >= seuil).mean()) if scores.size else None,
    }


# ---------------------------------------------------------------- main
def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("dossier", type=Path, help="un sous-dossier par sujet : 1.jpg, 2.jpg...")
    parser.add_argument("--sortie", type=Path, default=RACINE / "evaluation" / "resultats_visage")
    parser.add_argument("--far-cible", type=float, default=0.01)
    parser.add_argument("--sans-qualite", action="store_true", help="sans contrôle qualité")
    parser.add_argument("--attaque", type=Path, help="photos d'attaque, même structure")
    args = parser.parse_args(argv)
    args.sortie.mkdir(parents=True, exist_ok=True)

    gabarits, rejets = charger_gabarits(args.dossier, not args.sans_qualite)
    print(f"{len(gabarits)} sujets, {sum(map(len, gabarits.values()))} images retenues, "
          f"{len(rejets)} rejetées")
    for r in rejets:
        print(f"  rejet {r['image']} : {r['raison']}")

    lignes = construire_tentatives(gabarits)
    authentiques = [x["score"] for x in lignes if x["label"] == 1]
    imposteurs = [x["score"] for x in lignes if x["label"] == 0]
    if not authentiques or not imposteurs:
        sys.exit("Il faut au moins 2 sujets avec l'échantillon 1 et un autre échantillon valides.")

    with open(args.sortie / "scores_visage.csv", "w", newline="", encoding="utf-8") as f:
        champs = ["sujet", "echantillon", "reference", "label", "score"]
        ecrivain = csv.DictWriter(f, fieldnames=champs)
        ecrivain.writeheader()
        ecrivain.writerows(lignes)

    res, courbes = evaluer(authentiques, imposteurs, args.far_cible)
    res.update(n_sujets=len(gabarits), images_rejetees=rejets)
    if args.attaque:
        res["attaque_photo"] = test_attaque(args.attaque, gabarits, res["seuil_eer"])
    with open(args.sortie / "resultats.json", "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)
    tracer(args.sortie, authentiques, imposteurs, courbes, res)

    sec, cfg = res["seuil_securite"], res["seuil_config"]
    print(f"EER = {res['eer']:.2%} au seuil {res['seuil_eer']:.3f}")
    print(f"Seuil sécurité (FAR <= {args.far_cible:.0%}) : {sec['seuil']:.3f}, "
          f"FAR {sec['far']:.2%}, FRR {sec['frr']:.2%}")
    print(f"Seuil actuel ({cfg['seuil']}) : FAR {cfg['far']:.2%}, FRR {cfg['frr']:.2%}")
    print(f"Résultats dans {args.sortie}")


if __name__ == "__main__":
    main()
