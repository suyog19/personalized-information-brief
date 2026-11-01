"""SQLite-backed User Profile, Auto-Location Context, and Progressive Personalization Store.

Handles:
1. Multi-user accounts & role separation ('user' vs 'admin')
2. Automatic capture and persistence of browser/device location, timezone, currency, and expertise
3. Progressive profile enhancement after every query (extracting domain affinities, methodology
   preferences, and entity interests to enrich future Node 1 CanonicalIntent creation)
4. Privacy & GDPR 'Right to be Forgotten' (consent toggle + full learned-memory erasure)
5. Per-user budget quota & spend ledger tracking
"""

from __future__ import annotations

import hashlib
import sqlite3
from pathlib import Path
from typing import Any

from app.schemas import CanonicalIntent, LearnedUserTrait, UserProfile, utc_now_iso
from app.vector_store import tokenize


DEFAULT_USERS: list[UserProfile] = [
    UserProfile(
        user_id="ajay",
        username="ajay",
        display_name="Ajay Bhatt",
        role="user",
        expertise_level="Graduate ML Engineer",
        location_city="Bengaluru",
        location_country="India",
        timezone="Asia/Kolkata",
        currency="INR",
        locale="en-IN",
        preferred_domains=["ai_ml_systems", "mlops_observability"],
        domain_query_counts={"ai_ml_systems": 2, "mlops_observability": 1},
        learned_traits=[
            LearnedUserTrait(
                trait_id="tr_seed_01",
                category="methodology_preference",
                trait_text="Prefers empirical ablation metrics, quantitative benchmarks, and explicit caveats",
                confidence=0.92,
                source_query="Initial profile calibration",
            ),
            LearnedUserTrait(
                trait_id="tr_seed_02",
                category="domain_affinity",
                trait_text="Core focus on Hybrid Vector RAG, Cross-Model Judge evaluation, and MLOps",
                confidence=0.90,
                source_query="Initial profile calibration",
            ),
        ],
        memory_consent=True,
        daily_budget_usd=2.00,
        total_spend_usd=0.0,
        queries_count=3,
    ),
    UserProfile(
        user_id="alex_us",
        username="alex_us",
        display_name="Alex Rivera (US FinOps Lead)",
        role="user",
        expertise_level="Principal Cloud FinOps Architect",
        location_city="San Francisco",
        location_country="United States",
        timezone="America/Los_Angeles",
        currency="USD",
        locale="en-US",
        preferred_domains=["cloud_llm_serving"],
        domain_query_counts={"cloud_llm_serving": 2},
        learned_traits=[
            LearnedUserTrait(
                trait_id="tr_seed_03",
                category="entity_focus",
                trait_text="Focuses on US-East H100/A100 GPU cluster TCO, FP8 quantization, and TTFT SLAs",
                confidence=0.91,
                source_query="Initial profile calibration",
            ),
        ],
        memory_consent=True,
        daily_budget_usd=5.00,
        total_spend_usd=0.0,
        queries_count=2,
    ),
    UserProfile(
        user_id="admin",
        username="admin",
        display_name="PIB Platform Admin",
        role="admin",
        expertise_level="Staff AI Safety & Governance Operator",
        location_city="Mumbai",
        location_country="India",
        timezone="Asia/Kolkata",
        currency="INR",
        locale="en-IN",
        preferred_domains=["ai_ml_systems", "mlops_observability", "sports_analytics"],
        domain_query_counts={"ai_ml_systems": 3, "mlops_observability": 3},
        learned_traits=[
            LearnedUserTrait(
                trait_id="tr_seed_04",
                category="methodology_preference",
                trait_text="Audits SHA-256 citation provenance, hallucination withhold rates, and cost ceilings",
                confidence=0.95,
                source_query="System operator role baseline",
            ),
        ],
        memory_consent=True,
        daily_budget_usd=10.00,
        total_spend_usd=0.0,
        queries_count=6,
    ),
]


class UserProfileStore:
    """Persistent SQLite store for user profiles, auto-location context, and progressive learning."""

    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path or (Path(__file__).resolve().parent.parent / "data" / "runs.db")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
        self._seed_defaults()

    def _init_db(self) -> None:
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS user_profiles (
                    user_id TEXT PRIMARY KEY,
                    username TEXT NOT NULL,
                    role TEXT NOT NULL,
                    profile_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def _seed_defaults(self) -> None:
        with sqlite3.connect(str(self.db_path)) as conn:
            count = conn.execute("SELECT COUNT(*) FROM user_profiles").fetchone()[0]
            if count == 0:
                for profile in DEFAULT_USERS:
                    self.save_user(profile)

    def save_user(self, profile: UserProfile) -> UserProfile:
        profile.updated_at = utc_now_iso()
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO user_profiles
                (user_id, username, role, profile_json, updated_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    profile.user_id,
                    profile.username,
                    profile.role,
                    profile.model_dump_json(),
                    profile.updated_at,
                ),
            )
            conn.commit()
        return profile

    def get_user(self, user_id: str) -> UserProfile:
        with sqlite3.connect(str(self.db_path)) as conn:
            row = conn.execute(
                "SELECT profile_json FROM user_profiles WHERE user_id = ?",
                (user_id,),
            ).fetchone()
            if row:
                return UserProfile.model_validate_json(row[0])
        # Fallback to default 'ajay' if unknown user_id passed
        return DEFAULT_USERS[0].model_copy(deep=True)

    def list_users(self) -> list[UserProfile]:
        with sqlite3.connect(str(self.db_path)) as conn:
            rows = conn.execute(
                "SELECT profile_json FROM user_profiles ORDER BY updated_at DESC"
            ).fetchall()
            return [UserProfile.model_validate_json(r[0]) for r in rows]

    def create_or_update_user(self, payload: dict[str, Any]) -> UserProfile:
        user_id = str(payload.get("user_id") or payload.get("username") or "ajay").strip().lower()
        user_id = "".join(ch if (ch.isalnum() or ch in "_-") else "_" for ch in user_id)
        existing: UserProfile | None = None
        with sqlite3.connect(str(self.db_path)) as conn:
            row = conn.execute(
                "SELECT profile_json FROM user_profiles WHERE user_id = ?", (user_id,)
            ).fetchone()
            if row:
                existing = UserProfile.model_validate_json(row[0])

        if existing is None:
            existing = UserProfile(
                user_id=user_id,
                username=user_id,
                display_name=str(payload.get("display_name") or user_id.title()),
                role="admin" if payload.get("role") == "admin" else "user",
            )

        for field_name in (
            "display_name",
            "expertise_level",
            "location_city",
            "location_country",
            "timezone",
            "currency",
            "locale",
            "briefing_cadence",
        ):
            if field_name in payload and payload[field_name] is not None:
                setattr(existing, field_name, str(payload[field_name]).strip())

        if "role" in payload and payload["role"] in ("user", "admin"):
            existing.role = payload["role"]
        if "memory_consent" in payload and payload["memory_consent"] is not None:
            existing.memory_consent = bool(payload["memory_consent"])
        if "daily_budget_usd" in payload and payload["daily_budget_usd"] is not None:
            existing.daily_budget_usd = float(payload["daily_budget_usd"])
        if "preferred_domains" in payload and isinstance(payload["preferred_domains"], list):
            existing.preferred_domains = [str(x) for x in payload["preferred_domains"] if x]
        if "active_interests" in payload and isinstance(payload["active_interests"], list):
            existing.active_interests = [str(x).strip() for x in payload["active_interests"] if str(x).strip()]
        if "negative_exclusions" in payload and isinstance(payload["negative_exclusions"], list):
            existing.negative_exclusions = [str(x).strip() for x in payload["negative_exclusions"] if str(x).strip()]

        return self.save_user(existing)

    def erase_user_memory(self, user_id: str) -> UserProfile:
        """GDPR Right to be Forgotten: wipes all learned traits, seen history, and feedback memory."""
        profile = self.get_user(user_id)
        profile.learned_traits = []
        profile.domain_query_counts = {}
        profile.preferred_domains = []
        profile.seen_observation_refs = []
        profile.pinned_topics = []
        profile.disliked_topics = []
        return self.save_user(profile)

    def record_item_feedback(
        self,
        *,
        user_id: str,
        action: str,
        observation_ref: str = "",
        claim_text: str = "",
        topic_hint: str = "",
    ) -> dict[str, Any]:
        """3-Action Feedback Adaptation Loop:
        - PIN_BOOST ('More Like This / Pin'): Boosts matching entity embeddings/tokens in future retrieval.
        - MARK_SEEN ('Already Knew This / Seen'): Adds observation_ref to seen_observation_refs (lowers novelty without downvoting topic).
        - DISLIKE_EXCLUDE ('Mark as Irrelevant / Dislike'): Negatively weights topic/sub-domain in subsequent retrieval runs.
        """
        profile = self.get_user(user_id)
        toks = [t for t in tokenize(topic_hint or claim_text) if len(t) > 3][:4]
        phrase = topic_hint.strip() or (" ".join(toks[:3]) if toks else observation_ref)
        summary_msg = ""

        if action == "PIN_BOOST":
            if phrase and phrase not in profile.pinned_topics:
                profile.pinned_topics.insert(0, phrase)
            if phrase and phrase not in profile.active_interests:
                profile.active_interests.insert(0, phrase)
            trait_id = "tr_pin_" + hashlib.sha256(phrase.encode("utf-8")).hexdigest()[:8]
            if not any(t.trait_id == trait_id for t in profile.learned_traits):
                profile.learned_traits.insert(
                    0,
                    LearnedUserTrait(
                        trait_id=trait_id,
                        category="entity_focus",
                        trait_text=f"Pinned high-priority interest: {phrase} (+0.18 retrieval boost)",
                        confidence=0.96,
                        source_query=f"User feedback: More Like This on [{observation_ref}]",
                    ),
                )
            summary_msg = f"📌 Pinned '{phrase}' to Active Interests (+0.18 Rank Boost on future runs)."

        elif action == "MARK_SEEN":
            if observation_ref and observation_ref not in profile.seen_observation_refs:
                profile.seen_observation_refs.append(observation_ref)
            summary_msg = (
                f"👁️ Marked [{observation_ref}] as Already Seen. Future runs will apply Novelty Decay "
                f"(Sim(d, Seen)=1.0 → Novelty=0.15) without penalizing the topic."
            )

        elif action == "DISLIKE_EXCLUDE":
            if phrase and phrase not in profile.disliked_topics:
                profile.disliked_topics.insert(0, phrase)
            if phrase and phrase not in profile.negative_exclusions:
                profile.negative_exclusions.insert(0, phrase)
            summary_msg = (
                f"🚫 Added '{phrase}' to Negative Exclusions (-0.35 Rank Penalty in subsequent retrieval runs)."
            )

        self.save_user(profile)
        return {
            "status": "ok",
            "action": action,
            "summary": summary_msg,
            "profile": profile.model_dump(),
        }

    def enhance_profile_from_query(
        self,
        *,
        user_id: str,
        raw_query: str,
        canonical_intent: CanonicalIntent,
        cost_usd: float = 0.0,
    ) -> tuple[UserProfile, list[LearnedUserTrait]]:
        """Enhances the user's profile with signals extracted from the new query.

        Returns the updated UserProfile and the list of newly learned traits from this query.
        """
        profile = self.get_user(user_id)
        profile.queries_count += 1
        profile.total_spend_usd = round(profile.total_spend_usd + cost_usd, 6)

        if not profile.memory_consent:
            # Respect user privacy: record usage counters only, do not learn behavioral traits
            return self.save_user(profile), []

        new_traits: list[LearnedUserTrait] = []
        existing_texts = {t.trait_text.lower() for t in profile.learned_traits}

        def add_trait(
            category: str,
            text: str,
            confidence: float = 0.88,
        ) -> None:
            if text.lower() in existing_texts:
                return
            tid = "tr_" + hashlib.sha256(f"{user_id}:{text}".encode()).hexdigest()[:10]
            trait = LearnedUserTrait(
                trait_id=tid,
                category=category,  # type: ignore[arg-type]
                trait_text=text,
                confidence=confidence,
                source_query=raw_query[:120],
            )
            profile.learned_traits.insert(0, trait)
            existing_texts.add(text.lower())
            new_traits.append(trait)

        # 1. Update domain affinity counts & auto-promote frequent domains
        dom = canonical_intent.domain
        profile.domain_query_counts[dom] = profile.domain_query_counts.get(dom, 0) + 1
        if dom not in profile.preferred_domains:
            profile.preferred_domains.append(dom)
        add_trait(
            "domain_affinity",
            f"Active research interest in {dom.replace('_', ' ')} (queried {profile.domain_query_counts[dom]}x)",
            confidence=min(0.98, 0.80 + 0.04 * profile.domain_query_counts[dom]),
        )

        # 2. Extract methodology preferences from query patterns
        q_lower = raw_query.lower()
        if any(w in q_lower for w in ("compare", "vs", "versus", "tradeoff", "difference")):
            add_trait(
                "methodology_preference",
                "Requests structured comparative tradeoff analysis across competing options",
                confidence=0.91,
            )
        if any(w in q_lower for w in ("caveat", "limit", "variance", "sample", "uncertainty", "risk")):
            add_trait(
                "methodology_preference",
                "Requires explicit statistical sample caveats, variance bounds, and risk disclosures",
                confidence=0.93,
            )
        if any(w in q_lower for w in ("cost", "price", "budget", "tco", "gpu", "a100", "h100", "sla", "latency")):
            add_trait(
                "methodology_preference",
                f"Evaluates cloud infrastructure cost-efficiency and latency SLAs (currency context: {profile.currency})",
                confidence=0.90,
            )

        # 3. Extract specific entity/topic focus from query keywords
        tokens = tokenize(raw_query)
        notable_entities: list[str] = []
        entity_map = {
            "cricket": "Indian Test cricket & spin bowling analytics",
            "spin": "spin vs pace bowling wicket/batting averages",
            "bcci": "BCCI match telemetry & pitch bounce diagnostics",
            "rag": "Hybrid Vector RAG + BM25 reranking architectures",
            "bm25": "BM25 lexical + dense embedding fusion",
            "judge": "Cross-Model LLM-as-a-Judge faithfulness evaluation",
            "hallucination": "Hallucination mitigation & citation entailment gates",
            "prometheus": "Prometheus & Grafana MLOps alerting pipelines",
            "grafana": "Grafana observability dashboards & SLA monitoring",
            "quantization": "FP8/AWQ model quantization & serving throughput",
            "scholarship": "Graduate AI/Data Engineering reskilling & scholarship pathways",
        }
        for tok in tokens:
            if tok in entity_map and entity_map[tok] not in notable_entities:
                notable_entities.append(entity_map[tok])

        for ent in notable_entities[:2]:
            add_trait(
                "entity_focus",
                f"Investigates {ent}",
                confidence=0.89,
            )

        # 4. If query had custom domain terms not in entity_map, record top topical focus
        if not notable_entities and len(tokens) >= 3:
            top_terms = ", ".join(tokens[:4])
            add_trait(
                "entity_focus",
                f"Recent topical investigation: {top_terms}",
                confidence=0.84,
            )

        # Keep most recent 15 learned traits so profile stays crisp
        profile.learned_traits = profile.learned_traits[:15]
        self.save_user(profile)
        return profile, new_traits

