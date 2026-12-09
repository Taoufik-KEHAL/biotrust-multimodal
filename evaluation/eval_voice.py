"""Évaluation voix : FAR / FRR / EER sur LibriSpeech test-clean (jamais commité)."""

import argparse
import csv
import itertools
import random
from pathlib import Path

import numpy as np

from backend.app.biometrics.voice.matcher import VoiceModality
from evaluation.common_metrics import compute_eer, plot_roc, table_at_thresholds

ROOT = Path(__file__).resolve().parent
DEFAULT_DATA = ROOT / "datasets" / "LibriSpeech" / "test-clean"
OUT = ROOT / "results"


def collect(modality, data, n_spk, per_spk, rng):
    speakers = sorted(p for p in data.iterdir() if p.is_dir())
    rng.shuffle(speakers)
    embs = {}
    for spk in speakers:
        if len(embs) >= n_spk:
            break
        files = sorted(spk.rglob("*.flac"))
        rng.shuffle(files)
        vecs = []
        for f in files:
            if len(vecs) >= per_spk:
                break
            echantillon = f.read_bytes()
            if not modality.check_quality(echantillon).ok:
                continue
            vecs.append(modality.extract(echantillon))
        if len(vecs) >= 2:
            embs[spk.name] = vecs
            print(f"{spk.name}: {len(vecs)} enregistrements", flush=True)
    return embs


def build_scores(modality, embs, rng, max_impostor=5000):
    genuine = [
        modality.score(a, b)
        for vecs in embs.values()
        for a, b in itertools.combinations(vecs, 2)
    ]
    ids = list(embs)
    impostor = []
    for _ in range(max_impostor):
        s1, s2 = rng.sample(ids, 2)
        impostor.append(
            modality.score(rng.choice(embs[s1]), rng.choice(embs[s2]))
        )
    return np.array(genuine), np.array(impostor)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=DEFAULT_DATA)
    ap.add_argument("--speakers", type=int, default=20)
    ap.add_argument("--per-speaker", type=int, default=6)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    rng = random.Random(args.seed)
    OUT.mkdir(exist_ok=True)
    modality = VoiceModality()
    embs = collect(modality, args.data, args.speakers, args.per_speaker, rng)
    genuine, impostor = build_scores(modality, embs, rng)

    eer, thr = compute_eer(genuine, impostor)
    seuils = np.round(np.arange(0.2, 0.95, 0.1), 2)
    rows = table_at_thresholds(genuine, impostor, seuils)

    with open(OUT / "voice_table.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["seuil", "FAR", "FRR"])
        w.writeheader()
        w.writerows(rows)
    np.savez(OUT / "voice_scores.npz", genuine=genuine, impostor=impostor)
    plot_roc({"Voix (ECAPA)": (genuine, impostor)}, OUT / "roc_voice.png")

    print(
        f"\nLocuteurs: {len(embs)} | genuine: {len(genuine)} "
        f"| impostor: {len(impostor)}"
    )
    print(f"EER = {eer:.3%} au seuil {thr:.3f}")
    for r in rows:
        print(f"seuil {r['seuil']:.2f}  FAR {r['FAR']:.3%}  FRR {r['FRR']:.3%}")


if __name__ == "__main__":
    main()