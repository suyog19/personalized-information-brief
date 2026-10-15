"""Optional persistent, content-free ceiling for an explicitly funded local run."""

import json
import math
import os
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from pib.adapters.model.local_model_lock import LocalModelLock
from pib.core.errors import ErrorCategory
from pib.model.models import ModelRequest, ModelResponse
from pib.model.ports import ModelPort
from pib.model.schema import structured_schema
from pib.runtime.policy import fail, fingerprint


class LocalAcceptanceBudget:
    def __init__(self, provider: ModelPort, path: Path, input_price: float, output_price: float):
        self.provider, self.path = provider, path
        self.input_price, self.output_price = input_price, output_price
        self._lock = LocalModelLock()

    def _save(self, ledger: dict[str, Any]) -> None:
        temporary = self.path.with_suffix(".pending")
        temporary.write_text(json.dumps(ledger, indent=2) + "\n", encoding="utf-8")
        os.replace(temporary, self.path)

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        # A local runtime has one worker process. Serialize its reservations and
        # persist before provider dispatch; restart retains used/ambiguous slots.
        async with self._lock:
            ledger = json.loads(self.path.read_text(encoding="utf-8-sig"))
            if ledger.get("single_attempt_per_operation"):
                if any(
                    call["status"] != "COMPLETED"
                    or call.get("input_tokens") is None
                    or call.get("output_tokens") is None
                    for call in ledger["calls"]
                ):
                    raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "LOCAL_ACCEPTANCE_UNSETTLED")
                if any(
                    call["operation_hash"] == fingerprint(request.operation_ref)
                    for call in ledger["calls"]
                ):
                    raise fail(
                        ErrorCategory.RESOURCE_LIMIT_REACHED, "LOCAL_ACCEPTANCE_RETRY_DENIED"
                    )
            # A fresh approved allowance may cover an unchanged provider path
            # with conservative tariff ceilings (e.g. cache writes / auto tier).
            # Legacy allowances keep their configured rates and call behavior.
            input_price = ledger.get("input_token_price_ceiling_usd", self.input_price)
            output_price = ledger.get("output_token_price_ceiling_usd", self.output_price)
            if any(
                not isinstance(rate, (int, float))
                or isinstance(rate, bool)
                or not math.isfinite(rate)
                or rate < baseline
                for rate, baseline in (
                    (input_price, self.input_price),
                    (output_price, self.output_price),
                )
            ):
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "LOCAL_ACCEPTANCE_TARIFF_INVALID")
            reservation = (
                len(request.instructions.encode())
                + len(request.input_json.encode())
                + len(json.dumps(structured_schema(output_type)).encode())
                + 1024
            ) * input_price + request.max_output_tokens * output_price
            used = sum(call["charged_usd"] for call in ledger["calls"])
            if (
                not ledger.get("approval_ref")
                or len(ledger["calls"]) >= ledger["max_calls"]
                or used + reservation > ledger["max_usd"]
            ):
                raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "LOCAL_ACCEPTANCE_CEILING")
            call = {
                "operation_hash": fingerprint(request.operation_ref),
                "prompt_version": request.prompt_version,
                "status": "STARTED",
                "charged_usd": reservation,
                "input_token_price_ceiling_usd": input_price,
                "output_token_price_ceiling_usd": output_price,
            }
            ledger["calls"].append(call)
            self._save(ledger)
            try:
                response = await self.provider.generate(request, output_type)
            except BaseException:
                call["status"] = "AMBIGUOUS_OR_FAILED"
                self._save(ledger)
                raise
            if response.usage.input_tokens is not None and response.usage.output_tokens is not None:
                call.update(
                    input_tokens=response.usage.input_tokens,
                    output_tokens=response.usage.output_tokens,
                )
                call["charged_usd"] = (
                    response.usage.cost_usd
                    if response.usage.cost_usd is not None
                    else (
                        response.usage.input_tokens * input_price
                        + response.usage.output_tokens * output_price
                    )
                )
            call["status"] = "COMPLETED"
            self._save(ledger)
            return response
