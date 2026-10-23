"""Test-only, payload-free observation of otherwise masked launch exceptions."""

import re
import sys
import traceback
from functools import wraps
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def observe_launch(start):
    @wraps(start)
    async def observed(*args, **kwargs):
        try:
            return await start(*args, **kwargs)
        except Exception as error:
            try:
                # Never print exception messages, arguments, locals or request data.
                seen = set()
                current = error
                for _ in range(6):
                    if current is None or id(current) in seen:
                        break
                    seen.add(id(current))
                    sqlstate = getattr(current, "sqlstate", None)
                    state = (
                        sqlstate
                        if isinstance(sqlstate, str) and re.fullmatch(r"[A-Z0-9]{5}", sqlstate)
                        else "-"
                    )
                    print(
                        f"launch exception={type(current).__name__[:80]} sqlstate={state}",
                        file=sys.stderr,
                    )
                    for frame in traceback.extract_tb(current.__traceback__)[-12:]:
                        try:
                            relative = (
                                Path(frame.filename).resolve().relative_to(ROOT / "src" / "pib")
                            )
                        except ValueError:
                            continue
                        print(f"  src/pib/{relative.as_posix()}:{frame.lineno}", file=sys.stderr)
                    current = current.__cause__ or current.__context__
            except Exception:
                # Diagnostics must never replace the original launch exception.
                pass
            raise

    return observed
