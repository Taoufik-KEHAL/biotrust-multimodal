import pytest

from app.decision.fusion import decider, fusion_ponderee


def test_fusion_poids_du_projet():
    score = fusion_ponderee({"visage": 0.9, "voix": 0.7}, {"visage": 0.6, "voix": 0.4})
    assert score == pytest.approx(0.82)


def test_modalites_incoherentes():
    with pytest.raises(ValueError):
        fusion_ponderee({"visage": 0.9}, {"voix": 1.0})


def test_score_hors_bornes():
    with pytest.raises(ValueError):
        fusion_ponderee({"visage": 1.2}, {"visage": 1})


def test_decision_au_seuil():
    assert decider(0.7, 0.7) is True
    assert decider(0.69, 0.7) is False
