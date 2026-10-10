"""Prepared Pages MCP Extract payload: synthetic responses and denied networking."""

from __future__ import annotations

import json

from fixture_pages import ORIGIN, bind_cases, verify_local
from mcp_interception import capture


def main() -> None:
    verify_local()
    cases = [case for case in bind_cases(ORIGIN) if case["interface"] == "MCP"]
    if len(cases) != 1 or cases[0]["id"] != "mcp-extract":
        raise ValueError("only unexecuted MCP Extract may enter this offline harness")
    results = [capture(cases[0], mode) for mode in ("success", "429", "500", "timeout")]
    print(
        json.dumps(
            {
                "classification": "SYNTHETIC",
                "network": "denied",
                "provider_dispatches": 0,
                "results": results,
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
