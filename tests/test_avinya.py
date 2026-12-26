"""Unit, API, Scraper, and Eval regression tests for Avinya."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from avinya.config import SUPPORTED_LANGUAGES
from avinya.data.seed_university_corpus import seed_university_graph
from avinya.graph import InstitutionalKnowledgeGraph
from avinya.sarvam.tts import (
    chunk_for_tts,
    normalize_for_speech,
    sanitize_expressive_script,
    strip_performance_tags,
)
from avinya.scraper import PortalScraperService
from evals.run_evals import run_benchmark


client = TestClient(app)


def test_supported_languages_cover_ten_indian_languages_plus_english():
    assert len(SUPPORTED_LANGUAGES) == 11
    for code in ("hi-IN", "mr-IN", "ta-IN", "te-IN", "bn-IN", "gu-IN", "kn-IN", "ml-IN", "pa-IN", "od-IN", "en-IN"):
        assert code in SUPPORTED_LANGUAGES


def test_tts_chunking_and_tag_hygiene():
    tagged = "<happy>Good news! [LAUGH] </happy>" + ("Check Circular 19 for Sem 5 ATKT rules. " * 20)
    sanitized = sanitize_expressive_script(tagged)
    assert "<happy>" in sanitized
    assert "</happy>" not in sanitized

    stripped = strip_performance_tags(tagged)
    assert "<happy>" not in stripped
    assert "[LAUGH]" not in stripped
    chunks = chunk_for_tts(stripped, max_chars=480)
    assert len(chunks) >= 2
    assert all(len(c) <= 480 for c in chunks)


def test_roman_numeral_speech_normalizer():
    raw = "Internship is offered in VII or VIII semester under Section III of Ordinance IV, after clearing Sem V with ≥75% and §6.4."
    en_norm = normalize_for_speech(raw, language_code="en-IN")
    assert "seventh or eighth semester" in en_norm
    assert "Section 3" in en_norm
    assert "Ordinance 4" in en_norm
    assert "Semester fifth" in en_norm
    assert "at least 75 percent" in en_norm
    assert "Section 6.4" in en_norm
    # Must NOT corrupt standalone acronyms or voltage values
    assert normalize_for_speech("Use 5V power for IITM ATKT test", "en-IN") == "Use 5V power for IITM ATKT test"


def test_strict_workspace_isolation_no_cross_institute_leakage():
    # SSGMCE Shegaon must ONLY see SSGMCE_SGBAU + shared UGC — NEVER IIT_MADRAS or VIHANG_CLUB
    res_ssgmce = client.post(
        "/api/saathi/ask",
        json={
            "question": "Under IIT Madras B.Tech 2024 Ordinance R.1.12, what CGPA is needed for Honours?",
            "workspace_id": "ssgmce_shegaon",
            "include_audio": False,
        },
    )
    assert res_ssgmce.status_code == 200
    ssgmce_insts = {n.get("institution") for n in res_ssgmce.json()["traversed_nodes"]}
    assert "IIT_MADRAS" not in ssgmce_insts
    assert "VIHANG_CLUB" not in ssgmce_insts

    # Vihang Club (SSGMCE Shegaon) must ONLY see VIHANG_CLUB + shared DGCA_DRONE_FED — NEVER IIT_MADRAS or SSGMCE_SGBAU
    res_drone = client.post(
        "/api/saathi/ask",
        json={
            "question": "Under DGCA Drone Rules, do we need a UIN for a 1.8 kg Micro drone and what smoke stopper rule applies to Vihang Club F405?",
            "workspace_id": "vihang_club",
            "include_audio": False,
        },
    )
    assert res_drone.status_code == 200
    drone_insts = {n.get("institution") for n in res_drone.json()["traversed_nodes"]}
    assert drone_insts.issubset({"VIHANG_CLUB", "DGCA_DRONE_FED"})
    assert len(res_drone.json()["traversed_nodes"]) >= 1


    # Legal & Advocates Portal (Product 3) must ONLY see LEGAL_CHAMBERS + BNS_BNSS_LAW
    res_legal = client.post(
        "/api/saathi/ask",
        json={
            "question": "Under BNS 2023 which section replaces IPC 420 cheating, and what applies under CPC Order VII Rule 11?",
            "workspace_id": "legal_advocate",
            "include_audio": False,
        },
    )
    assert res_legal.status_code == 200
    legal_insts = {n.get("institution") for n in res_legal.json()["traversed_nodes"]}
    assert legal_insts.issubset({"LEGAL_CHAMBERS", "BNS_BNSS_LAW"})
    assert len(res_legal.json()["traversed_nodes"]) >= 1

    # CPC Order VII Roman numeral + Legal acronym lexicon normalization
    legal_norm = normalize_for_speech("Under CPC Order VII Rule 11 and BNS §318, attach BSA §63 certificate.", "en-IN")
    assert "Order 7" in legal_norm
    assert "Section 318" in legal_norm
    assert "C P C" in legal_norm


def test_rsi_monotone_lexicon_and_knowledge_gap_self_healing(tmp_path):
    from avinya.rsi import KnowledgeGapTracker, SpeechLexicon

    lex = SpeechLexicon(tmp_path / "lex.json")
    assert lex.promote_rule("TESTTOK", "T E S T", before_score=0.60, after_score=0.55) is False
    assert lex.promote_rule("TESTTOK", "T E S T", before_score=0.60, after_score=0.95) is True
    assert lex.apply("Check TESTTOK rule") == "Check T E S T rule"

    tracker = KnowledgeGapTracker(tmp_path / "gaps.json")
    g = tracker.record_gap("legal_advocate", "What is the 2030 Mars court filing fee?")
    assert g["status"] == "OPEN"
    tracker.mark_healed(g["id"], "CONDITIONAL", 0.92)
    assert tracker.list_gaps("legal_advocate")[0]["status"] == "SELF_HEALED"

    r_rsi = client.get("/api/admin/rsi/status")
    assert r_rsi.status_code == 200
    assert r_rsi.json()["speech_lexicon_rules"] >= 5


def test_create_new_isolated_workspace_api(tmp_path):
    from app.main import pipeline

    orig = pipeline.workspaces.storage_path
    pipeline.workspaces.storage_path = tmp_path / "ws.json"
    try:
        r = client.post(
            "/api/admin/workspaces",
            json={"name": "Aero Modelling Society", "kind": "CLUB", "shared_parents": ["DGCA_DRONE_FED"]},
        )
        assert r.status_code == 200
        body = r.json()
        assert body["id"] == "aero_modelling_society"
        assert body["shared_parents"] == ["DGCA_DRONE_FED"]
    finally:
        pipeline.workspaces.storage_path = orig
        pipeline.workspaces.load()


def test_scraper_antibot_detector():
    assert PortalScraperService._looks_antibot("<title>Attention Required! | Cloudflare</title>") is True
    assert PortalScraperService._looks_antibot("<html><body><h1>IIT Madras Ordinances</h1></body></html>") is False


def test_two_portal_html_routes_render():
    r_hub = client.get("/hub")
    assert r_hub.status_code == 200
    assert "AVINYA PIPELINE HUB" in r_hub.text
    assert "Vihang Club (SSGMCE Shegaon)" in r_hub.text

    r_user = client.get("/?workspace=vihang_club")
    assert r_user.status_code == 200
    assert "AVINYA SAATHI" in r_user.text

    r_admin = client.get("/admin?workspace=iit_madras")
    assert r_admin.status_code == 200
    assert "AVINYA FEEDER" in r_admin.text
    assert "1-CLICK WEB SCRAPER" in r_admin.text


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


def test_saathi_multihop_retrieval_and_abstention():
    res = client.post(
        "/api/saathi/ask",
        json={
            "question": "What are the ATKT and medical attendance condonation rules?",
            "language_code": "en-IN",
            "include_audio": False,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["verdict"] == "CONDITIONAL"
    assert body["is_grounded"] is True
    assert len(body["traversed_nodes"]) >= 2

    res_abs = client.post(
        "/api/saathi/ask",
        json={
            "question": "What is the exact 2029 underwater lunar colony cafeteria menu price?",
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
                "institution": "SSGMCE_SGBAU",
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


def test_admin_dictate_and_audio_briefing_studio():
    r_dic = client.post(
        "/api/admin/dictate",
        files={"audio": ("sample.webm", b"RIFF0000WAVE", "audio/webm")},
        data={"language_code": "en-IN"},
    )
    assert r_dic.status_code == 200
    assert "transcript" in r_dic.json()

    r_brief = client.post(
        "/api/admin/briefing",
        json={
            "workspace_id": "vihang_club",
            "topic": "Vihang Club projects, DGCA drone rules, and LiPo safety",
            "language_code": "en-IN",
            "expressive_tts": False,
        },
    )
    assert r_brief.status_code == 200
    body = r_brief.json()
    assert body["workspace_id"] == "vihang_club"
    assert len(body["script"]) > 20


def test_seed_eval_harness_graphrag_beats_naive_rag(tmp_path):
    from avinya.config import settings

    original_dir = settings.storage_dir
    settings.storage_dir = tmp_path
    try:
        kg = InstitutionalKnowledgeGraph(tmp_path / "knowledge_graph.json")
        seed_university_graph(kg)
        report = run_benchmark()
        assert report["avinya_graphrag_recall"] > report["naive_vector_rag_recall"]
        assert report["verdict_accuracy"] >= 0.85
    finally:
        settings.storage_dir = original_dir
