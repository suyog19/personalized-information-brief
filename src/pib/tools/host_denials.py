"""Host-wide robots refusals (opt-in v0.1, Academic Demo only).

A robots policy is published per host. When the policy itself cannot be used
(unavailable, redirected or requiring pacing that PIB has no scheduler for), every
page on that host is refused before any window is read. This version reports that
host, so other candidates on it can be recognised as blocked without another call.
A path-specific robots disallow stays specific to the attempted URL.
"""

import os
from urllib.parse import urlsplit

INSPECTION_HOST_DENIALS = "research-inspection-host-denials"
INSPECTION_HOST_DENIALS_VERSION = "v0.1"
INSPECTION_HOST_DENIALS_ENV = "PIB_RESEARCH_INSPECTION_HOST_DENIALS"


def inspection_host_denials_requested() -> bool:
    return os.environ.get(INSPECTION_HOST_DENIALS_ENV) == "1"


def url_host(url: object) -> str:
    """Exact lower-case host, as robots policies are scoped (no www folding)."""
    return (urlsplit(str(url)).hostname or "").lower()
