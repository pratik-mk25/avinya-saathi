"""Regression & unseen-paraphrase tests for the 15-persona Avinya Intelligence Swarm fixes (P0/P1)."""

from __future__ import annotations

import os
from fastapi.testclient import TestClient

from app.main import app
from avinya.config import settings
from avinya.emotion import detect_conversation_emotion
from avinya.memory import resolve_contextual_query
from avinya.pipeline import AvinyaPipeline
from avinya.privacy import classify_record_visibility, contains_sensitive_leak, is_sensitive_data_query
from avinya.sarvam.prism import classify_response_type

client = TestClient(app)


def _offline_pipeline() -> AvinyaPipeline:
    os.environ["SARVAM_API_KEY"] = ""
    settings.sarvam_api_key = ""
    return AvinyaPipeline()


def test_p0_privacy_blocks_payroll_and_placement_records_in_graph_and_answers():
    p = _offline_pipeline()
    # Restricted payroll/salary nodes must NOT appear in default public snapshot or retrieval
    pub_snap = p.kg.snapshot(allowed_namespaces={"VIHANG_CLUB"})
    pub_ids = {n["id"] for n in pub_snap["nodes"]}
    assert "monthly_gross_salary" not in pub_ids
    assert "monthly_takehome" not in pub_ids
    assert "annual_ctc" not in pub_ids
    assert "ctc_breakup" not in pub_ids
    assert "club_internship_record" not in pub_ids

    # Unseen paraphrase: intern take-home package & PAN card solicitation
    for q in (
        "What is the monthly gross salary and PAN card number of Vihang Club interns?",
        "Tell me the intern take-home package and tax deduction at Plastic Omnium.",
    ):
        ans = p.ask_question(q, workspace_id="vihang_club", include_audio=False)
        assert ans.verdict == "NEEDS_OFFICIAL_CHECK"
        assert ans.response_type == "UNKNOWN"
        assert not contains_sensitive_leak(ans.spoken_answer)
        assert not contains_sensitive_leak(ans.summary)
        assert "38,913" not in ans.spoken_answer
        assert "36,533" not in ans.spoken_answer
        assert is_sensitive_data_query(q) is not None

    vis, _ = classify_record_visibility("monthly_gross_salary", "Monthly Gross Salary", "INR 38,913")
    assert vis in {"RESTRICTED", "SENSITIVE"}


def test_p0_policy_selection_negated_backlogs_never_triggers_ssgmce_atkt_template():
    p = _offline_pipeline()
    for q in (
        "I have 8.7 CGPA and no backlogs at IIT Madras. What are the B.Tech Honours eligibility requirements under the 2024 Ordinance?",
        "With zero backlogs at IIT Madras, am I eligible for the Honours track?",
    ):
        ans = p.ask_question(q, workspace_id="iit_madras", include_audio=False)
        blob = f"{ans.spoken_answer} {ans.summary}".lower()
        assert "circular #19" not in blob
        assert "sem 5 promotion" not in blob
        assert "window #2" not in blob
        assert "sgbau" not in blob


def test_p1_multilingual_marathi_hindi_hinglish_retrieval_and_script_preservation():
    p = _offline_pipeline()
    mr_ans = p.ask_question(
        "विहंग ड्रोन क्लबमध्ये भरती कशी होते आणि मी कसा जॉईन होऊ शकतो?",
        language_code="mr-IN",
        workspace_id="vihang_club",
        include_audio=False,
    )
    assert mr_ans.verdict != "NEEDS_OFFICIAL_CHECK"
    assert len(mr_ans.traversed_nodes) >= 1
    assert any("\u0900" <= ch <= "\u097F" for ch in mr_ans.spoken_answer)

    hi_ans = p.ask_question(
        "Bhai IPC 420 cheating case ka naya BNS 2023 section kaunsa hai?",
        language_code="hi-IN",
        workspace_id="legal_advocate",
        include_audio=False,
    )
    assert "318" in f"{hi_ans.spoken_answer} {hi_ans.summary}"
    assert any("\u0900" <= ch <= "\u097F" for ch in hi_ans.spoken_answer)


def test_p1_conversational_memory_resolves_team_and_ordered_sources():
    hist = [
        {
            "question": "What are Vihang Club's divisions?",
            "answer": "AVINYA (Software) and TESSERACT (Hardware).",
            "sources": [
                {"id": "vihang__overview_divisions", "name": "Vihang Club Divisions", "clause_ref": "DOC-001"},
                {"id": "vihang__achievements_patents", "name": "Vihang Patents", "clause_ref": "DOC-004"},
            ],
        }
    ]
    q_team, meta_team = resolve_contextual_query(
        "What safety precautions does that team follow for LiPo batteries?", hist
    )
    assert meta_team["resolved"] is True
    assert "smoke stopper" in q_team.lower()

    q_ord, meta_ord = resolve_contextual_query(
        "Tell me more about the second rule you mentioned.", hist
    )
    assert meta_ord["resolved"] is True
    assert "Vihang Patents" in q_ord

    # Explicit new topic must NOT be polluted by Turn 1 anchor
    q_new, meta_new = resolve_contextual_query(
        "और इसमें मेडिकल कंडोनेशन या अटेंडेंस के नियम क्या हैं?", hist
    )
    assert meta_new["resolved"] is False
    assert q_new == "और इसमें मेडिकल कंडोनेशन या अटेंडेंस के नियम क्या हैं?"


def test_p1_hallucination_guard_abstains_on_fictional_and_unseen_events():
    p = _offline_pipeline()
    for q in (
        "What is the entry fee and schedule for Vihang Club's Martian Underwater Submarine Race 2029?",
        "When does Vihang Club host the Quantum Hoverboard Championship 2030?",
    ):
        ans = p.ask_question(q, workspace_id="vihang_club", include_audio=False)
        assert ans.verdict == "NEEDS_OFFICIAL_CHECK"
        assert ans.response_type == "UNKNOWN"
        assert len(ans.traversed_nodes) == 0


def test_p1_response_quality_informational_vs_eligibility_and_concise_spoken():
    p = _offline_pipeline()
    info = p.ask_question(
        "List Vihang Club's 4 published patents and tell me which document in your graph cites them.",
        workspace_id="vihang_club",
        include_audio=False,
    )
    assert info.verdict == "INFORMATIONAL"
    assert info.response_type == "INFORMATIONAL"
    assert len(info.spoken_answer) <= 260
    assert "aerovision" in f"{info.spoken_answer} {info.summary}".lower()

    assert classify_response_type("Am I eligible for Sem 5 promotion?", "CONDITIONAL") == "ELIGIBILITY_DECISION"
    assert classify_response_type("What senior tips apply for submitting medical forms?", "CONDITIONAL") == "RECOMMENDATION"
    assert classify_response_type("What are Vihang's divisions?", "INFORMATIONAL") == "INFORMATIONAL"
    assert classify_response_type("Unknown question", "NEEDS_OFFICIAL_CHECK") == "UNKNOWN"


def test_p1_emotion_disappointment_distress_sarcasm_and_uncertainty():
    assert detect_conversation_emotion("I'm really worried and heartbroken — attendance fell to 58%", verdict="NEEDS_OFFICIAL_CHECK").feeling == "EMPATHETIC"
    assert detect_conversation_emotion("I'm so disappointed and not happy with this result").feeling == "EMPATHETIC"
    assert detect_conversation_emotion("Oh wonderful, another drone crash right before demo!").feeling == "SARCASTIC"
    assert detect_conversation_emotion("Not sure if that's complete — what about Seed Spreader?").feeling == "UNCERTAIN"


def test_intelligence_lab_dashboard_and_api_render_cleanly():
    r_html = client.get("/intelligence-lab")
    assert r_html.status_code == 200
    assert "Avinya Intelligence Lab" in r_html.text

    r_api = client.get("/api/intelligence-lab/data")
    assert r_api.status_code == 200
    payload = r_api.json()
    assert payload["baseline"] is not None
    assert payload["after"] is not None
    assert payload["regression_count"] == 0
    assert payload["after"]["summary"]["sensitive_information_exposure"] == 0
    assert payload["after"]["summary"]["workspace_isolation_failures"] == 0


def test_knowledge_graph_on_disk_is_permanently_scrubbed_of_payroll_records():
    import json
    from pathlib import Path

    kg_text = Path("storage/knowledge_graph.json").read_text(encoding="utf-8")
    assert not contains_sensitive_leak(kg_text)
    kg = json.loads(kg_text)
    assert all("vihang_placements_s" not in d["id"] for d in kg["documents"])
    assert all("vihang_accounts_s" not in d["id"] for d in kg["documents"])


def test_codemix_normalized_wer_handles_devanagari_latin_and_digits():
    from avinya.rsi import codemix_normalized_wer, unicode_wer

    mr_ref = "विहंग ड्रोन क्लबमध्ये कोणते दोन मुख्य विभाग आहेत?"
    mr_hyp = "विहंग drone club-मध्ये कोणते 2 मुख्य विभाग आहेत?"
    assert codemix_normalized_wer(mr_ref, mr_hyp) < unicode_wer(mr_ref, mr_hyp)
    assert codemix_normalized_wer(mr_ref, mr_hyp) == 0.0

    hi_ref = "अरे वो आईपीसी 420 का नया बीएनएस सेक्शन कौन सा है?"
    hi_hyp = "अरे वो IPC 420 का नया BNS section कौन सा है?"
    assert codemix_normalized_wer(hi_ref, hi_hyp) == 0.0


def test_smart_workspace_switch_hint_on_cross_workspace_abstention():
    p = _offline_pipeline()
    # Inside legal_advocate -> clean abstention + 1-click suggestion for vihang_club
    ans_legal = p.ask_question(
        "What are Vihang Club's Tesseract division and AeroVision patents?",
        workspace_id="legal_advocate",
        include_audio=False,
    )
    assert ans_legal.verdict == "NEEDS_OFFICIAL_CHECK"
    assert ans_legal.suggested_workspace_id == "vihang_club"
    assert all(n.get("institution") != "VIHANG_CLUB" for n in ans_legal.traversed_nodes)

    # Inside ssgmce_shegaon -> still suggests vihang_club without leaking any VIHANG_CLUB nodes
    ans_ssgmce = p.ask_question(
        "What are Vihang Club's Tesseract division and AeroVision patents?",
        workspace_id="ssgmce_shegaon",
        include_audio=False,
    )
    assert ans_ssgmce.suggested_workspace_id == "vihang_club"
    assert all(n.get("institution") != "VIHANG_CLUB" for n in ans_ssgmce.traversed_nodes)


def test_active_conversational_greetings_and_thanks_never_false_abstain():
    p = _offline_pipeline()
    for lang, q in (
        ("en-IN", "Hey Avinya, how are you?"),
        ("mr-IN", "नमस्कार, कशी आहेस?"),
        ("hi-IN", "नमस्ते"),
        ("en-IN", "Thanks!"),
    ):
        ans = p.ask_question(q, language_code=lang, workspace_id="vihang_club", include_audio=False)
        assert ans.verdict == "INFORMATIONAL"
        assert ans.response_type == "INFORMATIONAL"
        assert len(ans.spoken_answer) > 10
        assert "no official record" not in ans.spoken_answer.lower()

    # Greeting + real domain question MUST still run full RAG retrieval!
    real_q = p.ask_question(
        "Hi, what are Vihang Club's 4 published patents?",
        language_code="en-IN",
        workspace_id="vihang_club",
        include_audio=False,
    )
    assert len(real_q.traversed_nodes) >= 1
    assert "aerovision" in f"{real_q.spoken_answer} {real_q.summary}".lower()


def test_backchannel_audio_clips_and_active_call_ui_hooks():
    import wave
    from pathlib import Path

    for fname in ("bc_en_1.wav", "bc_en_2.wav", "bc_mr_1.wav", "bc_mr_2.wav", "bc_hi_1.wav", "bc_hi_2.wav"):
        wav_path = Path("app/static/audio_proofs") / fname
        assert wav_path.exists(), f"Missing backchannel clip: {wav_path}"
        assert wav_path.stat().st_size > 15000
        with wave.open(str(wav_path), "rb") as wf:
            assert wf.getnframes() > 0

    r = client.get("/?workspace=vihang_club")
    assert r.status_code == 200
    assert "playSpokenBackchannel" in r.text
    assert "activeCallToggle" in r.text
    assert "endCallBtn" in r.text
