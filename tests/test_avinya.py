"""Unit, API, and Eval regression tests for Avinya."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from avinya.config import SUPPORTED_LANGUAGES
from avinya.sarvam.tts import chunk_for_tts, strip_performance_tags
from evals.run_evals import run_benchmark


client = TestClient(app)


def test_supported_languages_cover_ten_indian_languages_plus_english():
    assert len(SUPPORTED_LANGUAGES) == 11
    for code in ("hi-IN", "mr-IN", "ta-IN", "te-IN", "bn-IN", "gu-IN", "kn-IN", "ml-IN", "pa-IN", "od-IN", "en-IN"):
        assert code in SUPPORTED_LANGUAGES


def test_tts_chunking_and_tag_stripping():
    tagged = "<happy>Good news! [LAUGH] " + ("Check Circular 19 for Sem 5 ATKT rules. " * 20)
    stripped = strip_performance_tags(tagged)
    assert "<happy>" not in stripped
    assert "[LAUGH]" not in stripped
    chunks = chunk_for_tts(stripped, max_chars=480)
    assert len(chunks) >= 2
    assert all(len(c) <= 480 for c in chunks)


def test_two_portal_html_routes_render():
    r_user = client.get("/")
    assert r_user.status_code == 200
    assert "AVINYA SAATHI" in r_user.text

    r_admin = client.get("/admin")
    assert r_admin.status_code == 200
    assert "AVINYA FEEDER" in r_admin.text


def test_health_and_languages_api():
    r_health = client.get("/health")
    assert r_health.status_code == 200
    data = r_health.json()
    assert data["status"] == "ok"
    assert data["supported_languages"] == 11
    assert data["graph_nodes"] >= 8

    r_langs = client.get("/api/languages")
    assert r_langs.status_code == 200
    assert r_langs.json()["count"] == 11


def test_saathi_multihop_amendment_and_abstention():
    # Multi-hop Sem 5 ATKT + Medical Condonation query
    res = client.post(
        "/api/saathi/ask",
        json={
            "question": "I have 2 backlogs in Sem 4 and 71% attendance with medical leave — can I get promoted to Sem 5?",
            "language_code": "en-IN",
            "include_audio": False,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["verdict"] == "CONDITIONAL"
    assert body["is_grounded"] is True
    node_ids = {n["id"] for n in body["traversed_nodes"]}
    assert "circular_19_nep" in node_ids
    assert "attendance_3_1_medical" in node_ids

    # Out-of-scope abstention guard (anti-hallucination)
    res_abs = client.post(
        "/api/saathi/ask",
        json={
            "question": "What is the exact 2027 international PhD hostel laundry refund penalty?",
            "language_code": "en-IN",
            "include_audio": False,
        },
    )
    assert res_abs.status_code == 200
    assert res_abs.json()["verdict"] == "NEEDS_OFFICIAL_CHECK"


def test_admin_feeder_incremental_ingest_and_publish(tmp_path):
    from app.main import pipeline

    original_path = pipeline.kg.storage_path
    pipeline.kg.storage_path = tmp_path / "test_kg.json"
    try:
        res = client.post(
            "/api/admin/ingest/text",
            json={
                "title": "Exam Circular #25 — Grace Marks Rule",
                "content": "Students missing passing marks by up to 3 marks in a single theory paper qualify for grace marks.",
                "category": "CIRCULAR",
                "language": "en-IN",
            },
        )
        assert res.status_code == 200
        assert res.json()["merge_stats"]["nodes_added"] >= 1

        pub = client.post("/api/admin/publish")
        assert pub.status_code == 200
        assert pub.json()["published"] is True
    finally:
        pipeline.kg.storage_path = original_path
        pipeline.kg.load()


def test_eval_harness_graphrag_beats_naive_rag():
    report = run_benchmark()
    assert report["avinya_graphrag_recall"] > report["naive_vector_rag_recall"]
    assert report["verdict_accuracy"] >= 0.85
