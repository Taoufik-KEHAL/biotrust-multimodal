from app.decision.policy import decide

BONS = {"visage": 0.9, "voix": 0.9}


def test_acces_zone_b_chimiste():
    assert decide("chimiste", "actif", "B", BONS).granted


def test_role_non_autorise():
    d = decide("magasinier", "actif", "B", BONS)
    assert not d.granted and d.reason == "role_non_autorise"


def test_compte_suspendu():
    d = decide("chimiste", "suspendu", "B", BONS)
    assert not d.granted and d.reason == "compte_suspendu"


def test_score_insuffisant():
    d = decide("chimiste", "actif", "B", {"visage": 0.1, "voix": 0.1})
    assert not d.granted and d.reason == "score_insuffisant"


def test_score_manquant():
    d = decide("chimiste", "actif", "B", {"visage": 0.9})
    assert not d.granted and d.reason == "score_manquant"


def test_zone_a_mot_de_passe_faux():
    d = decide("magasinier", "actif", "A", {"visage": 0.9}, password_ok=False)
    assert not d.granted and d.reason == "mot_de_passe_invalide"


def test_zone_a_acces_ok():
    assert decide("magasinier", "actif", "A", {"visage": 0.9}, password_ok=True).granted


def test_zone_inconnue():
    assert decide("chimiste", "actif", "Z", BONS).reason == "zone_inconnue"