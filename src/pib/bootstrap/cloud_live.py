"""Opt-in cloud DEV funding checks; existing ledgers retain all money authority.

Legacy USD10 model / USD40 Research partitions include outstanding holds.
Explicit v0.2 authority may select smaller partitions for a fresh DEV window.
Research's PostgreSQL programme accounts for its own models and discovery. These
partitions never borrow from each other or replenish on restart.
"""

import argparse
import hashlib
import json
import math
import stat
from pathlib import Path

from pib.adapters.model.local_acceptance_budget import conversation_spend
from pib.application.model_catalog import STANDARD_TOKEN_PRICES, TARIFF_VERSION, supported_model
from pib.bootstrap.research import load_research_configuration, source_policy_control
from pib.tools.source_policy import PolicyUnavailable

AUTHORITY = Path("/research-configuration/cloud-live-authority.json")
CONFIGURATION = Path("/research-configuration/research.json")
LEDGER = Path("/acceptance/model-ledger.json")


def protected_file(path: Path, maximum: int) -> bytes:
    info = path.lstat()
    if (
        not stat.S_ISREG(info.st_mode)
        or info.st_nlink != 1
        or stat.S_IMODE(info.st_mode) & 0o077
        or info.st_size > maximum
        or any(parent.is_symlink() for parent in path.parents)
    ):
        raise ValueError("Cloud live configuration requires protected retained files")
    return path.read_bytes()


def validate_live_files(
    authority_path: Path = AUTHORITY,
    configuration_path: Path = CONFIGURATION,
    ledger_path: Path = LEDGER,
    *,
    fresh: bool = False,
    source_policy_witness: Path | None = None,
) -> str:
    authority_bytes = protected_file(authority_path, 4096)
    authority = json.loads(authority_bytes)
    configuration_bytes = protected_file(configuration_path, 131072)
    ledger = json.loads(protected_file(ledger_path, 1000000))
    if (
        set(authority)
        != {
            "version",
            "approval_ref",
            "programme_ref",
            "research_sha256",
            "model_usd",
            "research_usd",
        }
        or authority["version"]
        not in {
            "cloud-live-partition-v0.1",
            "cloud-live-partition-v0.2",
            "cloud-live-partition-v0.3",
        }
        or not isinstance(authority["approval_ref"], str)
        or not authority["approval_ref"].strip()
        or len(authority["approval_ref"]) > 512
        or any(
            isinstance(authority[key], bool)
            or not isinstance(authority[key], (int, float))
            or not math.isfinite(authority[key])
            or not 0 < authority[key] <= maximum
            for key, maximum in (("model_usd", 10), ("research_usd", 40))
        )
        or (
            authority["version"] == "cloud-live-partition-v0.1"
            and (authority["model_usd"], authority["research_usd"]) != (10, 40)
        )
        or authority["research_sha256"] != hashlib.sha256(configuration_bytes).hexdigest()
    ):
        raise ValueError("Cloud live authority differs from the supported bounded partitions")
    configuration = load_research_configuration(configuration_path)
    program = configuration.program
    try:
        witness = source_policy_control(
            configuration, directory=source_policy_witness, required=True
        )
        assert witness is not None
        with witness.guard():
            active = witness.state()
            if active is not None and any(
                rule.version.grant.acquisition_origin != "INDEPENDENT_ORIGINAL"
                for rule in active.policy.rules
            ):
                raise PolicyUnavailable("Live source policy contains non-original authority")
    except PolicyUnavailable:
        raise ValueError("Cloud source-policy authority unavailable") from None
    prices = STANDARD_TOKEN_PRICES["openai"].get(program.model)
    if (
        not configuration.valid()
        or not configuration.discovery_admitted()
        or (active is None and not configuration.source_rights)
        or (
            active is None
            and not any(
                source.allow_fetch
                and source.allow_retain
                and source.acquisition_origin == "INDEPENDENT_ORIGINAL"
                for source in configuration.source_rights
            )
        )
        or any(
            source.acquisition_origin != "INDEPENDENT_ORIGINAL"
            for source in configuration.source_rights
        )
        or configuration.provider_discovery_authority
        or program.program_ref != authority["programme_ref"]
        or program.approval_ref != authority["approval_ref"]
        or program.model_provider != "openai"
        or not supported_model("openai", program.model)
        or prices != (program.input_token_price_usd, program.output_token_price_usd)
        or program.tariff_ref != TARIFF_VERSION
        or program.approved_budget_usd != authority["research_usd"]
        or program.uat_reserve_usd != 0
        or program.stage != "DEVELOPMENT"
        or not program.brief_composition_approval_ref
        or any(
            (
                program.recurring_approval_ref,
                program.personalization_approval_ref,
                program.world_knowledge_approval_ref,
                program.attention_approval_ref,
                program.communication_meaning_version,
            )
        )
        or program.limits.max_cost_usd
        > (4 if authority["version"] == "cloud-live-partition-v0.3" else 3)
        or program.limits.max_model_calls > 30
        or program.limits.max_tool_calls > 20
        or program.limits.operation_timeout_seconds > 180
    ):
        raise ValueError(
            "Cloud live programme requires bounded OpenAI/Exa/original-source authority"
        )
    if (
        ledger.get("approval_ref") != authority["approval_ref"]
        or isinstance(ledger.get("max_usd"), bool)
        or ledger.get("max_usd") != authority["model_usd"]
        or isinstance(ledger.get("max_calls"), bool)
        or not isinstance(ledger.get("max_calls"), int)
        or not 1 <= ledger["max_calls"] <= 200
        or ledger.get("single_attempt_per_operation") is not True
        or not isinstance(ledger.get("calls"), list)
        or len(ledger["calls"]) > ledger["max_calls"]
        or ledger.get("input_token_price_ceiling_usd") != prices[0]
        or ledger.get("output_token_price_ceiling_usd") != prices[1]
        or any(key.startswith("conversation_") for key in ledger)
    ):
        raise ValueError("Cloud live requires the exact single-attempt model ledger partition")
    exposure = conversation_spend(ledger)
    if (
        not math.isfinite(exposure)
        or exposure > authority["model_usd"]
        or (fresh and ledger["calls"])
    ):
        raise ValueError("Cloud live model exposure exceeds its retained partition")
    return hashlib.sha256(authority_bytes).hexdigest()


if __name__ == "__main__":
    # Validation only: no provider, database mutation or financial admission.
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fresh", action="store_true")
    parser.add_argument("--source-policy-witness", type=Path)
    args = parser.parse_args()
    print(validate_live_files(fresh=args.fresh, source_policy_witness=args.source_policy_witness))
