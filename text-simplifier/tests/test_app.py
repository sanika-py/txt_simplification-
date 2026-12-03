import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "backend"))

from fastapi.testclient import TestClient
from app.langdetect import detect_language
from app.main import app
from app.rules import simplify_rules


def test_detect():
    assert detect_language("The weather is nice today.") == "en"
    assert detect_language("सरकार ने लोगों की मदद के लिए योजनाएँ शुरू की हैं।") == "hi"
    assert detect_language("सरकारने लोकांच्या मदतीसाठी योजना सुरू केल्या आहेत.") == "mr"


def test_english_rules():
    out = simplify_rules("Individuals who require assistance should contact us prior to commencing.", "en")
    assert "People" in out and "need help" in out and "before" in out


def test_hindi_rules():
    assert "इस्तेमाल" in simplify_rules("इस औषधि का उपयोग न करें।", "hi")


def test_marathi_rules():
    assert "वापर" in simplify_rules("याचा उपयोग करू नये.", "mr")
    assert "मदतीसाठी" in simplify_rules("नागरिकांच्या सहाय्यासाठी योजना आहे.", "mr")


def test_long_sentence_split():
    s = ("The committee reviewed every proposal carefully over several weeks, and it decided "
         "that the original plan needed major changes before any money could be spent.")
    assert simplify_rules(s, "en").count(".") >= 2


def test_api():
    with TestClient(app) as c:
        assert c.get("/health").json()["status"] == "ok"
        r = c.post("/simplify", json={"text": "Please utilize the form."}).json()
        assert r["language"] == "en" and "use" in r["simplified"]
        assert c.post("/simplify", json={"text": ""}).status_code == 422
