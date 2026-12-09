"""Tests des métriques d'évaluation visage (P1), sans photo ni modèle."""

import numpy as np
import pytest

from evaluation import eval_face


def test_eer_classes_qui_se_chevauchent():
    res, _ = eval_face.evaluer([0.9, 0.8, 0.7, 0.4], [0.1, 0.2, 0.3, 0.6])
    assert res["eer"] == pytest.approx(0.25, abs=0.01)
    assert 0.3 < res["seuil_eer"] < 0.7


def test_eer_nul_si_classes_separees():
    res, _ = eval_face.evaluer([0.9, 0.8], [0.1, 0.2])
    assert res["eer"] == pytest.approx(0.0)
    assert 0.2 < res["seuil_eer"] <= 0.8


def test_seuil_securite_respecte_le_far():
    rng = np.random.default_rng(0)
    res, _ = eval_face.evaluer(rng.uniform(0.4, 1, 200), rng.uniform(0, 0.6, 200), 0.01)
    assert res["seuil_securite"]["far"] <= 0.01


def test_protocole_reference_echantillon_1():
    v = {i: np.full(128, i, np.float32) for i in range(4)}
    gabarits = {"sujet_01": {"1": v[0], "2": v[0]}, "sujet_02": {"1": v[3], "2": v[3]}}
    lignes = eval_face.construire_tentatives(gabarits)
    assert len(lignes) == 4  # 2 tentatives x 2 références
    assert sum(x["label"] for x in lignes) == 2
    assert all(x["echantillon"] == "2" for x in lignes)
    assert all(x["score"] == pytest.approx(1.0) for x in lignes if x["label"] == 1)
