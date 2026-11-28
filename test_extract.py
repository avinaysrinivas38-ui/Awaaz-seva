from app.extract import _fallback


def test_streetlight_english():
    r = _fallback("The street light near Madhapur bus stop has not worked for 1 week")
    assert r["intent"] == "file_complaint"
    assert r["category"] == "streetlight"
    assert "Madhapur" in r["location_text"]
    assert r["duration"] == "1 week"


def test_water_hindi():
    assert _fallback("hamare ghar ke paas pani ka nal leak ho raha hai")["category"] == "water"


def test_garbage_telugu():
    assert _fallback("మా వీధిలో చెత్త పేరుకుపోయింది")["category"] == "garbage"


def test_status_intent():
    assert _fallback("meri complaint ka status kya hai")["intent"] == "check_status"
