"""Agent-facing selection, inspection and advisory scratch; no model dispatch."""
import copy

from inspection import candidate_eligibility

TOOL_VERSION = "research-efficiency-v1"


class ResearchTools:
    def __init__(self, fixed_context, inspector, search):
        self.fixed_context = copy.deepcopy(fixed_context)
        self.inspector, self.search = inspector, search
        self.candidates, self.history, self.findings = {}, [], {}
        meaning = fixed_context["accepted_intent"]["semantic_payload"]
        self.aspects = {"goal": meaning["goal"]["text"]}
        for i, requirement in enumerate(meaning.get("requirements", [])):
            if requirement["strength"] == "REQUIRED" and requirement["polarity"] == "INCLUDE":
                self.aspects[f"requirement-{i + 1}"] = requirement["meaning"]["text"]

    def catalog(self):
        return {
            "version": TOOL_VERSION,
            "discover": "Agent selects an admitted provider/query. Candidates carry preliminary inspection eligibility; discovery metadata is not evidence.",
            "inspect_source": "Agent selects a URL, optional section_ref from its index, start offset and limit (1..24000). index_only returns section metadata, never evidence. Cached snapshots still require current authorization/rights.",
            "record_finding": "Agent records an aspect_id, summary and inspected passage IDs, or an unresolved reason with empty IDs. Links are unverified scratch judgments, not established support.",
            "finish": "Agent may finish at any point with its own SUPPORTED/PARTIAL/INCONCLUSIVE proposal. Independent evaluator and publication controls still apply.",
            "source_classes": [{"host": host, "allowed_path_pattern": rights["path_regex"],
                                "description": (f"Public original documents under {rights['path_regex'][:-2]}"
                                                if rights["path_regex"].endswith(".*") else
                                                "Licensed public original documents; candidate annotations apply the exact path rule"),
                                "rights_class": rights["license"]}
                               for host, rights in sorted(self.inspector.hosts.items())],
            "progress_semantics": "New source-body characters are acquisition progress, not proof of relevance/entailment. Repeated or denied actions show no new evidence; no streak forces a tool/provider or stop.",
        }

    def advisory(self):
        aspects = []
        for ref, meaning in self.aspects.items():
            finding = self.findings.get(ref, {})
            aspects.append({"aspect_id": ref, "requested_meaning": meaning,
                            "status": "EVIDENCE_LINKED_UNVERIFIED" if finding.get("evidence_ids") else "UNRESOLVED",
                            "finding": copy.deepcopy(finding)})
        streak = 0
        for action in reversed(self.history):
            if action["new_evidence_characters"] > 0:
                break
            streak += 1
        return {
            "authority": "ADVISORY_SCRATCH_ONLY",
            "aspects": aspects,
            "actions_without_new_inspected_evidence": streak,
            "last_actions": copy.deepcopy(self.history[-6:]),
            "eligible_candidates": [copy.deepcopy(c) for c in self.candidates.values()
                                    if c["inspection_eligibility"]["inspectable_under_current_admission"]],
            "agent_options": ["reconsider query/source/passage selection", "continue if useful",
                              "finish truthfully with gaps"],
        }

    def model_input(self):
        # Existing methodology and exact accepted context are untouched.
        return {"fixed_context": copy.deepcopy(self.fixed_context), "tools": self.catalog(),
                "advisory_research_state": self.advisory()}

    def execute(self, action):
        name = action.get("action")
        novel, discovery = 0, 0
        if name == "discover":
            # The supplied adapter enforces admitted providers, authorization and
            # financial checks before dispatch. This package supplies no adapter.
            rows = self.search(action["provider"], action["query"])
            result = {"candidates": [candidate_eligibility(c, self.inspector.hosts) for c in rows],
                      "search_results_are_evidence": False}
            for candidate in result["candidates"]:
                url = candidate.get("url")
                if not isinstance(url, str):
                    continue
                if url not in self.candidates and candidate["inspection_eligibility"]["inspectable_under_current_admission"]:
                    discovery += 1
                self.candidates[url] = copy.deepcopy(candidate)
        elif name == "inspect_source":
            result = self.inspector.inspect(action["url"], **{
                k: action[k] for k in ("section", "start", "limit", "index_only") if k in action})
            novel = result["new_evidence_characters"]
        elif name == "record_finding":
            ref, ids = action["aspect_id"], action.get("evidence_ids", [])
            if ref not in self.aspects or not isinstance(ids, list) or any(
                evidence not in self.inspector.observations for evidence in ids
            ):
                result = {"error": "unknown aspect or uninspected evidence reference"}
            elif not isinstance(action.get("summary"), str) or not action["summary"].strip():
                result = {"error": "missing finding or unresolved explanation"}
            else:
                self.findings[ref] = {"summary": action["summary"], "evidence_ids": list(ids),
                                     "basis": "agent assessment, not independently verified"}
                result = {"recorded": True, "authoritative_support": False}
        elif name == "finish":
            # No forced terminal label, automatic rewrite or publication operation.
            result = {"proposal": copy.deepcopy(action["outcome"]), "publication_authorized": False}
        else:
            result = {"error": "unknown action; agent chooses an available capability"}
        self.history.append({"action": name, "new_evidence_characters": novel,
                             "new_eligible_candidates": discovery,
                             "outcome": "new_passage" if novel else "no_new_inspected_evidence"})
        return {"result": result, "advisory_research_state": self.advisory()}

    def review_packet(self, proposal):
        return {"fixed_context": copy.deepcopy(self.fixed_context),
                "proposal": copy.deepcopy(proposal),
                "original_inspected_observations": copy.deepcopy(list(self.inspector.observations.values()))}
