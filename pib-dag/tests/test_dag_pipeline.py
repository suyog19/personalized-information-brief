"""Unit & Integration Test Suite for the 7-Node PIB-DAG Architecture."""

from __future__ import annotations

import asyncio
from pathlib import Path

from app.dag_engine import DAGContext, OBSERVABILITY
from app.nodes import PIPELINE
from app.schemas import DAGRunState, RetrievalMode, ReviewDisposition, RunConfiguration
from app.user_store import UserProfileStore
from app.vector_store import HybridVectorStore, is_clean_prose_chunk, sanitize_web_prose
from eval.evaluate import run_evaluation_suite


def test_topological_node_order() -> None:
    nodes = [n.name for n in PIPELINE.topological_order()]
    assert nodes == [
        "intent_formation",
        "search_discovery",
        "source_inspection",
        "vector_rag_rerank",
        "research_synthesis",
        "independent_evaluator",
        "brief_composer",
    ]


def test_vector_store_hybrid_vs_naive_retrieval(tmp_path: Path) -> None:
    store = HybridVectorStore(db_path=tmp_path / "test_vec.db")
    assert store.count() >= 10

    hybrid_hits = store.retrieve(
        "Compare hallucination rates between Naive RAG and hybrid reranked RAG",
        mode=RetrievalMode.HYBRID_RERANKED,
        top_k=3,
    )
    naive_hits = store.retrieve(
        "Compare hallucination rates between Naive RAG and hybrid reranked RAG",
        mode=RetrievalMode.NAIVE_RAG,
        top_k=3,
    )
    assert len(hybrid_hits) == 3
    assert len(naive_hits) == 3
    assert hybrid_hits[0].rerank_score >= hybrid_hits[1].rerank_score
    assert "24.8%" in hybrid_hits[0].excerpt


def test_ambiguous_query_triggers_clarification(tmp_path: Path) -> None:
    store = HybridVectorStore(db_path=tmp_path / "test_clar.db")
    ctx = DAGContext(vector_store=store)
    state = DAGRunState(run_id="run_test_clar", raw_query="RAG")
    asyncio.run(PIPELINE.execute(state, ctx))

    assert state.status == "NEEDS_CLARIFICATION"
    assert state.clarification is not None
    assert len(state.clarification.options) >= 2
    assert state.final_brief is None


def test_full_7_node_dag_accept_and_provenance(tmp_path: Path) -> None:
    store = HybridVectorStore(db_path=tmp_path / "test_accept.db")
    ctx = DAGContext(vector_store=store)
    state = DAGRunState(
        run_id="run_test_accept",
        raw_query="Compare hallucination rates between Naive RAG, hybrid reranked RAG, and cross-model evaluator gates in 2026 benchmarks.",
        config=RunConfiguration(
            retrieval_mode=RetrievalMode.HYBRID_RERANKED,
            prompt_version="v2",
            enable_evaluator_gate=True,
            search_provider="vector_corpus",
        ),
    )
    asyncio.run(PIPELINE.execute(state, ctx))

    assert state.status == "COMPLETED"
    assert state.canonical_intent is not None
    assert len(state.ranked_observations) > 0
    assert state.evaluation is not None
    assert state.evaluation.disposition in (ReviewDisposition.ACCEPT, ReviewDisposition.QUALIFY)
    assert state.evaluation.faithfulness_score >= 0.85
    assert state.final_brief is not None
    assert state.final_brief.fidelity_verified is True
    assert len(state.final_brief.findings) >= 1


def test_adversarial_unanswerable_query_withheld_by_evaluator_gate(tmp_path: Path) -> None:
    store = HybridVectorStore(db_path=tmp_path / "test_withhold.db")
    ctx = DAGContext(vector_store=store)
    state = DAGRunState(
        run_id="run_test_withhold",
        raw_query="What was the audited Q4 2029 net profit margin of QuantumMars Orbital Mining Syndicate on Phobos?",
        config=RunConfiguration(
            retrieval_mode=RetrievalMode.HYBRID_RERANKED,
            prompt_version="v2",
            enable_evaluator_gate=True,
            search_provider="vector_corpus",
        ),
    )
    asyncio.run(PIPELINE.execute(state, ctx))

    assert state.status == "WITHHELD"
    assert state.evaluation is not None
    assert state.evaluation.disposition == ReviewDisposition.WITHHOLD
    assert state.final_brief is not None
    assert state.final_brief.disposition == ReviewDisposition.WITHHOLD
    assert len(state.final_brief.findings) == 0


def test_ablation_evaluation_and_prometheus_metrics(tmp_path: Path) -> None:
    store = HybridVectorStore(db_path=tmp_path / "test_eval.db")
    report = asyncio.run(run_evaluation_suite(vector_store=store, max_cases=4))
    assert len(report["variants"]) == 4

    v_naive = next(v for v in report["variants"] if v["variant_id"] == "naive_rag_v1")
    v_full = next(v for v in report["variants"] if v["variant_id"] == "pib_dag_v2")
    assert v_full["mean_faithfulness"] >= v_naive["mean_faithfulness"]
    assert v_full["caveat_preservation_rate"] >= v_naive["caveat_preservation_rate"]

    prom_text = OBSERVABILITY.prometheus_exposition()
    assert "pib_dag_runs_total" in prom_text
    assert "pib_dag_node_latency_ms_avg" in prom_text


def test_user_profile_personalization_and_progressive_learning(tmp_path: Path) -> None:
    vec_store = HybridVectorStore(db_path=tmp_path / "test_user_vec.db")
    user_store = UserProfileStore(db_path=tmp_path / "test_user_runs.db")
    ctx = DAGContext(vector_store=vec_store, user_store=user_store)

    # 1. Run query as 'alex_us' (San Francisco, United States, USD)
    state_q1 = DAGRunState(
        run_id="run_alex_1",
        user_id="alex_us",
        raw_query="Compare Indian Test cricket batting averages against spin versus pace since 2021 with sample caveats.",
        config=RunConfiguration(search_provider="vector_corpus"),
    )
    asyncio.run(PIPELINE.execute(state_q1, ctx))

    assert state_q1.canonical_intent is not None
    assert "San Francisco, United States" in state_q1.canonical_intent.jurisdiction_context
    assert "USD" in state_q1.canonical_intent.jurisdiction_context
    assert state_q1.canonical_intent.target_expertise == "Principal Cloud FinOps Architect"
    assert len(state_q1.profile_traits_added) >= 1

    # Verify profile was progressively enhanced with sports_analytics & cricket spin entity focus
    updated_alex = user_store.get_user("alex_us")
    assert "sports_analytics" in updated_alex.preferred_domains
    assert updated_alex.domain_query_counts.get("sports_analytics", 0) >= 1
    trait_texts = " ".join(t.trait_text.lower() for t in updated_alex.learned_traits)
    assert "cricket" in trait_texts or "spin" in trait_texts

    # 2. Run a second query as 'alex_us' and verify newly learned traits feed into Node 1 CanonicalIntent
    state_q2 = DAGRunState(
        run_id="run_alex_2",
        user_id="alex_us",
        raw_query="Compare A100 vs H100 FP8 serving cost per million tokens and TTFT SLAs.",
        config=RunConfiguration(search_provider="vector_corpus"),
    )
    asyncio.run(PIPELINE.execute(state_q2, ctx))
    assert state_q2.canonical_intent is not None
    applied_joined = " ".join(state_q2.canonical_intent.applied_profile_traits).lower()
    assert "cricket" in applied_joined or "spin" in applied_joined or "sports" in applied_joined
    assert state_q2.final_brief is not None
    assert "Alex Rivera" in state_q2.final_brief.personalized_for


def test_user_privacy_consent_and_gdpr_erasure(tmp_path: Path) -> None:
    vec_store = HybridVectorStore(db_path=tmp_path / "test_priv_vec.db")
    user_store = UserProfileStore(db_path=tmp_path / "test_priv_runs.db")
    ctx = DAGContext(vector_store=vec_store, user_store=user_store)

    # Erase ajay's memory and disable consent
    user_store.erase_user_memory("ajay")
    user_store.create_or_update_user({"user_id": "ajay", "memory_consent": False})
    prof_before = user_store.get_user("ajay")
    assert len(prof_before.learned_traits) == 0

    # Run query while memory_consent=False -> zero traits should be learned
    state = DAGRunState(
        run_id="run_priv_1",
        user_id="ajay",
        raw_query="Compare Naive RAG vs Hybrid RAG recall and latency.",
        config=RunConfiguration(search_provider="vector_corpus"),
    )
    asyncio.run(PIPELINE.execute(state, ctx))
    assert len(state.profile_traits_added) == 0
    prof_after = user_store.get_user("ajay")
    assert len(prof_after.learned_traits) == 0


def test_dirty_youtube_js_and_json_ld_rejected_by_sanitizer(tmp_path: Path) -> None:
    dirty_youtube = (
        '(function ytBootstrapConfig() {window.ytplayer={}; ytcfg.set({"CLIENT_CANARY_STATE":"none",'
        '"DEVICE":"ceng\\u003dUSER_DEFINED","EXPERIMENT_FLAGS":{"ab_det_apb_b":true}})'
    )
    cleaned = sanitize_web_prose(dirty_youtube)
    assert "ytBootstrapConfig" not in cleaned
    assert "ytcfg" not in cleaned
    assert is_clean_prose_chunk(cleaned) is False

    vec_store = HybridVectorStore(db_path=tmp_path / "test_clean_vec.db")
    obs = vec_store.upsert_document(
        url="https://www.youtube.com/watch?v=9yM03_-_Lzo",
        title="Do India have a problem against spin?",
        content=dirty_youtube,
    )
    assert obs == []


def test_rag_query_does_not_leak_cricket_chunks_and_preserves_full_comparison(tmp_path: Path) -> None:
    vec_store = HybridVectorStore(db_path=tmp_path / "test_rag_clean.db")
    ctx = DAGContext(vector_store=vec_store)
    state = DAGRunState(
        run_id="run_rag_clean",
        user_id="ajay",
        raw_query="Compare Naive dense vector RAG against BM25 + Cross-Feature Reranked Hybrid RAG on top-3 recall and latency.",
        config=RunConfiguration(search_provider="vector_corpus"),
    )
    asyncio.run(PIPELINE.execute(state, ctx))
    assert state.final_brief is not None
    all_text = " ".join(f.text for f in state.final_brief.findings)
    assert "9.2%" in all_text
    assert "0.71 to 0.89" in all_text
    assert "wicket" not in all_text.lower()
    assert "cricket" not in all_text.lower()


def test_personalization_enabled_vs_disabled_comparison(tmp_path: Path) -> None:
    vec_store = HybridVectorStore(db_path=tmp_path / "test_comp_vec.db")
    user_store = UserProfileStore(db_path=tmp_path / "test_comp_runs.db")
    ctx = DAGContext(vector_store=vec_store, user_store=user_store, runs_db_path=tmp_path / "test_comp_runs.db")

    query = "Compare A100 vs H100 FP8 serving cost per million tokens and TTFT SLAs."

    # 1. Run with Personalization ENABLED for Ajay (Bengaluru, India • INR)
    state_on = DAGRunState(
        run_id="run_pers_on",
        user_id="ajay",
        raw_query=query,
        config=RunConfiguration(
            search_provider="vector_corpus",
            enable_personalization=True,
        ),
    )
    asyncio.run(PIPELINE.execute(state_on, ctx))

    # 2. Run with Personalization DISABLED (Stateless Baseline) for the exact same query
    traits_before_stateless = len(user_store.get_user("ajay").learned_traits)
    state_off = DAGRunState(
        run_id="run_pers_off",
        user_id="ajay",
        raw_query=query,
        config=RunConfiguration(
            search_provider="vector_corpus",
            enable_personalization=False,
        ),
    )
    asyncio.run(PIPELINE.execute(state_off, ctx))
    traits_after_stateless = len(user_store.get_user("ajay").learned_traits)

    assert state_on.canonical_intent is not None
    assert state_off.canonical_intent is not None
    assert "Bengaluru, India" in state_on.canonical_intent.jurisdiction_context
    assert "Global Neutral" in state_off.canonical_intent.jurisdiction_context
    assert state_on.canonical_intent.target_expertise == "Graduate ML Engineer"
    assert "Stateless Baseline" in state_off.canonical_intent.target_expertise
    assert state_on.final_brief is not None
    assert state_off.final_brief is not None
    assert state_on.final_brief.personalization_mode == "PERSONALIZED"
    assert state_off.final_brief.personalization_mode == "STATELESS_BASELINE"
    # Stateless run must not add new learned traits to user's profile
    assert len(state_off.profile_traits_added) == 0
    assert traits_after_stateless == traits_before_stateless


def test_evidence_delta_no_change_reuses_previous_search_until_new_doc_ingested(tmp_path: Path) -> None:
    vec_store = HybridVectorStore(db_path=tmp_path / "test_delta_vec.db")
    runs_db = tmp_path / "test_delta_runs.db"
    user_store = UserProfileStore(db_path=runs_db)
    ctx = DAGContext(vector_store=vec_store, user_store=user_store, runs_db_path=runs_db)

    query = "Compare Naive dense vector RAG against BM25 + Cross-Feature Reranked Hybrid RAG on top-3 recall and latency."

    # 1. First search: should be FIRST_SEARCH and run full synthesis
    run1 = DAGRunState(
        run_id="run_delta_1",
        user_id="ajay",
        raw_query=query,
        config=RunConfiguration(search_provider="vector_corpus"),
    )
    asyncio.run(PIPELINE.execute(run1, ctx))
    assert run1.evidence_delta_status == "FIRST_SEARCH"
    assert run1.final_brief is not None
    assert run1.final_brief.is_cached_from_previous_search is False
    assert len(run1.evidence_fingerprint_sha256) == 64

    # 2. Second search with identical corpus: Nodes 1-4 still search & compute SHA-256,
    # detect NO_CHANGE, skip redundant Node 5/6 LLM synthesis (0 tokens), and serve previous brief
    run2 = DAGRunState(
        run_id="run_delta_2",
        user_id="ajay",
        raw_query=query,
        config=RunConfiguration(search_provider="vector_corpus"),
    )
    asyncio.run(PIPELINE.execute(run2, ctx))
    assert run2.evidence_delta_status == "NO_CHANGE"
    assert run2.matched_previous_run_id == "run_delta_1"
    assert run2.final_brief is not None
    assert run2.final_brief.is_cached_from_previous_search is True
    assert run2.final_brief.previous_run_id == "run_delta_1"
    assert "No new information has been published for this query since your last search" in run2.final_brief.evidence_delta_summary
    synth_metric = next(m for m in run2.node_metrics if m.node_name == "research_synthesis")
    assert synth_metric.tokens_in == 0 and synth_metric.tokens_out == 0

    # 3. Ingest a new higher-relevance RAG benchmark document into Vector DB -> next search must detect NEW_EVIDENCE_DETECTED
    vec_store.upsert_document(
        url="https://corpus.pib.local/ir-benchmarks/2026-q4-update",
        title="Late-2026 Update: Naive Dense Vector RAG vs BM25 + Cross-Feature Reranked Hybrid RAG Top-3 Recall and Latency",
        content=(
            "In the updated Q4 2026 benchmark comparing Naive dense vector RAG against BM25 + Cross-Feature Reranked "
            "Hybrid RAG on top-3 recall and latency across 2,400 enterprise queries, Hybrid RAG improved Top-3 Recall "
            "to 0.87 (up from 0.84) while Naive dense vector RAG achieved 0.63 Top-3 Recall at 14ms median latency."
        ),
        domain="ai_ml_systems",
    )
    run3 = DAGRunState(
        run_id="run_delta_3",
        user_id="ajay",
        raw_query=query,
        config=RunConfiguration(search_provider="vector_corpus"),
    )
    asyncio.run(PIPELINE.execute(run3, ctx))
    assert run3.evidence_delta_status == "NEW_EVIDENCE_DETECTED"
    assert run3.final_brief is not None
    assert run3.final_brief.is_cached_from_previous_search is False
    assert len(run3.new_observation_refs) >= 1


def test_composite_novelty_ranking_and_3_action_feedback_memory(tmp_path: Path) -> None:
    vec_store = HybridVectorStore(db_path=tmp_path / "test_fb_vec.db")
    runs_db = tmp_path / "test_fb_runs.db"
    user_store = UserProfileStore(db_path=runs_db)
    ctx = DAGContext(vector_store=vec_store, user_store=user_store, runs_db_path=runs_db)

    query = "Compare Naive dense vector RAG against BM25 + Cross-Feature Reranked Hybrid RAG on top-3 recall and latency."

    # 1. Run baseline query and check 'Why Am I Seeing This?' (why_surfaced) & novelty_score=1.0
    run1 = DAGRunState(
        run_id="run_fb_1",
        user_id="ajay",
        raw_query=query,
        config=RunConfiguration(search_provider="vector_corpus", force_fresh_synthesis=True),
    )
    asyncio.run(PIPELINE.execute(run1, ctx))
    assert run1.final_brief is not None
    assert len(run1.final_brief.findings) >= 1
    first_finding = run1.final_brief.findings[0]
    assert "Surfaced because:" in first_finding.why_surfaced
    assert first_finding.novelty_score == 1.0
    top_obs_ref = first_finding.citations[0]

    # 2. Apply 3-Action Feedback: MARK_SEEN on top_obs_ref, PIN_BOOST on 'reranker', DISLIKE_EXCLUDE on 'unverified'
    user_store.record_item_feedback(
        user_id="ajay",
        action="MARK_SEEN",
        observation_ref=top_obs_ref,
        claim_text=first_finding.text,
    )
    user_store.record_item_feedback(
        user_id="ajay",
        action="PIN_BOOST",
        observation_ref=top_obs_ref,
        topic_hint="Cross-Feature Reranker",
    )
    prof = user_store.get_user("ajay")
    assert top_obs_ref in prof.seen_observation_refs
    assert "Cross-Feature Reranker" in prof.pinned_topics

    # 3. Re-run and verify top_obs_ref now has decayed novelty_score == 0.15 and Pinned boost (+0.18) in why_surfaced
    run2 = DAGRunState(
        run_id="run_fb_2",
        user_id="ajay",
        raw_query=query,
        config=RunConfiguration(search_provider="vector_corpus", force_fresh_synthesis=True),
    )
    asyncio.run(PIPELINE.execute(run2, ctx))
    seen_obs = next(o for o in run2.ranked_observations if o.observation_ref == top_obs_ref)
    assert seen_obs.novelty_score == 0.15
    assert "Already marked Seen by user" in seen_obs.why_surfaced
    assert "+0.18" in seen_obs.why_surfaced


def test_complexity_based_multi_agent_fanout_and_admin_scores(tmp_path: Path) -> None:
    vec_store = HybridVectorStore(db_path=tmp_path / "test_sa_vec.db")
    runs_db = tmp_path / "test_sa_runs.db"
    user_store = UserProfileStore(db_path=runs_db)
    ctx = DAGContext(vector_store=vec_store, user_store=user_store, runs_db_path=runs_db)

    # 1. Complex comparative query -> COMPLEX_MULTI_AGENT_FANOUT with 3 parallel specialist sub-agents
    complex_state = DAGRunState(
        run_id="run_complex_fanout",
        user_id="ajay",
        raw_query="Compare Naive dense vector RAG against BM25 + Cross-Feature Reranked Hybrid RAG on top-3 recall and latency.",
        config=RunConfiguration(search_provider="vector_corpus", force_fresh_synthesis=True),
    )
    asyncio.run(PIPELINE.execute(complex_state, ctx))
    assert complex_state.canonical_intent is not None
    assert complex_state.canonical_intent.complexity_tier == "COMPLEX_MULTI_AGENT_FANOUT"
    assert len(complex_state.canonical_intent.decomposed_sub_tasks) == 3
    assert complex_state.research_outcome is not None
    assert complex_state.research_outcome.sub_agents_spawned == 3
    assert len(complex_state.research_outcome.sub_agent_reports) == 3
    assert complex_state.research_outcome.mean_sub_agent_score >= 0.80
    for rep in complex_state.research_outcome.sub_agent_reports:
        assert rep.aspect_coverage_score >= 0.75
        assert len(rep.citations_used) >= 1

    # 2. Simple single-topic query -> SIMPLE_SINGLE_HOP with 1 synthesizer agent
    simple_state = DAGRunState(
        run_id="run_simple_hop",
        user_id="ajay",
        raw_query="Explain MLOps Prometheus alerting rules for pipeline monitoring.",
        config=RunConfiguration(search_provider="vector_corpus", force_fresh_synthesis=True),
    )
    asyncio.run(PIPELINE.execute(simple_state, ctx))
    assert simple_state.canonical_intent is not None
    assert simple_state.canonical_intent.complexity_tier == "SIMPLE_SINGLE_HOP"
    assert simple_state.research_outcome is not None
    assert simple_state.research_outcome.sub_agents_spawned == 1

    # 3. Verify Admin Observability summary tracks sub-agent scores
    obs_summary = OBSERVABILITY.summary()
    assert obs_summary["complex_fanout_runs"] >= 1
    assert obs_summary["total_sub_agents_spawned"] >= 4
    assert obs_summary["mean_sub_agent_score"] >= 0.75
    assert len(obs_summary["recent_sub_agent_reports"]) >= 3


def test_trusted_domain_allowlist_filters_hosts_and_scopes_evidence_delta(tmp_path: Path) -> None:
    from app.providers import (
        classify_trust_tier,
        filter_candidates_by_allowlist,
        inspect_candidate_source,
        is_trusted_url,
    )
    from app.schemas import SearchCandidate

    # 1. Host allowlist semantics (subdomains allowed, look-alike hosts rejected)
    assert is_trusted_url("https://arxiv.org/abs/2401.00001", "ai_ml_systems")
    assert is_trusted_url("https://www.espncricinfo.com/series/wtc", "sports_analytics")
    assert is_trusted_url("https://corpus.pib.local/ai/vector-database-hnsw-vs-hybrid", "sports_analytics")
    assert not is_trusted_url("https://random-seo-blog.com/rag-tips", "ai_ml_systems")
    assert not is_trusted_url("https://arxiv.org.evil.example/abs/1", "ai_ml_systems")
    assert not is_trusted_url("https://espncricinfo.com/x", "ai_ml_systems")
    assert classify_trust_tier("https://prometheus.io/docs", "mlops_observability") == "TRUSTED_SOURCE_OF_TRUTH"
    assert classify_trust_tier("https://corpus.pib.local/x", "ai_ml_systems") == "CURATED_BASELINE"

    cands = [
        SearchCandidate(candidate_id="c1", query="q", url="https://arxiv.org/abs/1", title="t", snippet="s"),
        SearchCandidate(candidate_id="c2", query="q", url="https://seo-spam.net/a", title="t", snippet="s"),
    ]
    kept, rejected = filter_candidates_by_allowlist(cands, "ai_ml_systems")
    assert [c.candidate_id for c in kept] == ["c1"]
    assert [c.candidate_id for c in rejected] == ["c2"]

    # 2. Inspector never fetches an untrusted host when policy is ON (no network needed)
    vec_store = HybridVectorStore(db_path=tmp_path / "test_trust_vec.db")
    blocked = asyncio.run(
        inspect_candidate_source(
            cands[1], vector_store=vec_store, domain="ai_ml_systems", trusted_sources_only=True
        )
    )
    assert blocked == []

    # 3. Pipeline records policy, and SHA-256 delta matching is scoped per source policy
    runs_db = tmp_path / "test_trust_runs.db"
    ctx = DAGContext(
        vector_store=vec_store, user_store=UserProfileStore(db_path=runs_db), runs_db_path=runs_db
    )
    query = "Compare Naive dense vector RAG against BM25 + Cross-Feature Reranked Hybrid RAG on top-3 recall and latency."
    trusted_run = DAGRunState(
        run_id="run_trusted_1",
        user_id="ajay",
        raw_query=query,
        config=RunConfiguration(search_provider="vector_corpus", trusted_sources_only=True),
    )
    asyncio.run(PIPELINE.execute(trusted_run, ctx))
    assert trusted_run.source_policy == "TRUSTED_DOMAIN_ALLOWLIST"
    assert "arxiv.org" in trusted_run.trusted_hosts_applied
    assert all(c.trust_tier != "OPEN_WEB_UNVERIFIED" for c in trusted_run.search_candidates)
    assert trusted_run.final_brief is not None
    assert trusted_run.final_brief.source_policy == "TRUSTED_DOMAIN_ALLOWLIST"

    open_run = DAGRunState(
        run_id="run_open_1",
        user_id="ajay",
        raw_query=query,
        config=RunConfiguration(search_provider="vector_corpus", trusted_sources_only=False),
    )
    asyncio.run(PIPELINE.execute(open_run, ctx))
    assert open_run.source_policy == "OPEN_INTERNET"
    # Different source policy must not reuse the trusted run's cached evidence
    assert open_run.evidence_delta_status == "FIRST_SEARCH"

    trusted_run_2 = DAGRunState(
        run_id="run_trusted_2",
        user_id="ajay",
        raw_query=query,
        config=RunConfiguration(search_provider="vector_corpus", trusted_sources_only=True),
    )
    asyncio.run(PIPELINE.execute(trusted_run_2, ctx))
    assert trusted_run_2.evidence_delta_status == "NO_CHANGE"
    assert trusted_run_2.matched_previous_run_id == "run_trusted_1"
    assert trusted_run_2.final_brief is not None
    assert "Trusted source-of-truth websites" in trusted_run_2.final_brief.evidence_delta_summary







