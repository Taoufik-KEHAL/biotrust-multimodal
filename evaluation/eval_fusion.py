"""P2 : comparaison fusion vs modalités seules (visage, voix, fusion pondérée).

Entrées (jamais commitées) :
    evaluation/results/voice_scores.npz          produit par eval_voice.py
    evaluation/resultats_visage/scores_visage.csv produit par eval_face.py

Les deux modalités viennent de jeux de données différents. On forme donc des paires
fictives : authentique visage + authentique voix, imposteur visage + imposteur voix,
tirés au hasard (hypothèse d'indépendance des modalités).

Lancement depuis la racine du dépôt :

    python -m evaluation.eval_fusion
"""

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from backend.app.decision.fusion import fusion_ponderee
from evaluation.common_metrics import compute_eer, plot_roc, table_at_thresholds

ROOT = Path(__file__).resolve().parent
DEFAULT_VOICE = ROOT / "results" / "voice_scores.npz"
DEFAULT_FACE = ROOT / "resultats_visage" / "scores_visage.csv"
OUT = ROOT / "results"


def load_voice(path):
    data = np.load(path)
    return np.asarray(data["genuine"], float), np.asarray(data["impostor"], float)


def load_face(path):
    genuine, impostor = [], []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            (genuine if row["label"] == "1" else impostor).append(float(row["score"]))
    return np.array(genuine), np.array(impostor)


def make_pairs(face, voice, rng):
    """Tire sans remise autant de scores que la plus petite des deux listes."""
    n = min(len(face), len(voice))
    f = rng.choice(face, size=n, replace=False)
    v = rng.choice(voice, size=n, replace=False)
    return f, v


def fuse(face, voice, w_face):
    poids = {"visage": w_face, "voix": 1.0 - w_face}
    return np.array(
        [
            fusion_ponderee(
                {"visage": float(np.clip(a, 0, 1)), "voix": float(np.clip(b, 0, 1))},
                poids,
            )
            for a, b in zip(face, voice, strict=True)
        ]
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--voice", type=Path, default=DEFAULT_VOICE)
    ap.add_argument("--face", type=Path, default=DEFAULT_FACE)
    ap.add_argument("--w-face", type=float, default=0.5, help="poids du visage dans [0, 1]")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    rng = np.random.default_rng(args.seed)
    g_voice, i_voice = load_voice(args.voice)
    g_face, i_face = load_face(args.face)

    g_f, g_v = make_pairs(g_face, g_voice, rng)
    i_f, i_v = make_pairs(i_face, i_voice, rng)

    g_fus = fuse(g_f, g_v, args.w_face)
    i_fus = fuse(i_f, i_v, args.w_face)

    eer_face, thr_face = compute_eer(g_f, i_f)
    eer_voice, thr_voice = compute_eer(g_v, i_v)
    eer_fus, thr_fus = compute_eer(g_fus, i_fus)

    balayage = []
    for w in np.round(np.arange(0.0, 1.01, 0.1), 1):
        e, t = compute_eer(fuse(g_f, g_v, w), fuse(i_f, i_v, w))
        balayage.append({"w_visage": float(w), "eer": e, "seuil": t})

    seuils = np.round(np.arange(0.2, 0.95, 0.1), 2)
    rows = table_at_thresholds(g_fus, i_fus, seuils)

    OUT.mkdir(exist_ok=True)
    resultats = {
        "n_paires_authentiques": int(len(g_f)),
        "n_paires_imposteurs": int(len(i_f)),
        "w_visage": args.w_face,
        "eer": {"visage": eer_face, "voix": eer_voice, "fusion": eer_fus},
        "seuil_eer": {"visage": thr_face, "voix": thr_voice, "fusion": thr_fus},
        "balayage_poids": balayage,
    }
    with open(OUT / "fusion_results.json", "w", encoding="utf-8") as f:
        json.dump(resultats, f, indent=2, ensure_ascii=False)
    with open(OUT / "fusion_table.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["seuil", "FAR", "FRR"])
        w.writeheader()
        w.writerows(rows)
    plot_roc(
        {
            "Visage": (g_f, i_f),
            "Voix": (g_v, i_v),
            f"Fusion (w visage = {args.w_face})": (g_fus, i_fus),
        },
        OUT / "roc_fusion.png",
    )

    print(f"Paires: {len(g_f)} authentiques | {len(i_f)} imposteurs")
    print(f"EER visage = {eer_face:.3%} au seuil {thr_face:.3f}")
    print(f"EER voix   = {eer_voice:.3%} au seuil {thr_voice:.3f}")
    print(f"EER fusion = {eer_fus:.3%} au seuil {thr_fus:.3f} (w visage = {args.w_face})")
    print("Balayage du poids visage :")
    for b in balayage:
        print(f"  w = {b['w_visage']:.1f}  EER {b['eer']:.3%}")


if __name__ == "__main__":
    main()