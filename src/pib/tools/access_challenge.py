"""Versioned recognition of automated-access challenge pages (CAPTCHA, bot checks).

A site may answer an automated read with HTTP 200 and an interstitial instead of
the requested document: a CAPTCHA, a "checking your browser" page or a bot
block. That text is not the source and must not be admitted as evidence. Under
``research-access-challenge`` v0.1 such a page is reported as UNAVAILABLE, like
any other failed acquisition. Nothing is bypassed or retried; the site's answer
is respected and the investigation can choose another source.

Recognition is deliberately conservative: the page must be short and carry a
challenge phrase, so an ordinary article that mentions CAPTCHAs is unaffected.
"""

import os
import re

ACCESS_CHALLENGE = "research-access-challenge"
ACCESS_CHALLENGE_VERSION = "v0.1"
ACCESS_CHALLENGE_ENV = "PIB_RESEARCH_ACCESS_CHALLENGE"
ACCESS_CHALLENGE_REASON = "Source returned an automated-access challenge page; no evidence admitted"

# A challenge interstitial is short; real documents that discuss CAPTCHAs are not.
MAX_CHALLENGE_CHARACTERS = 2000
_PHRASES = (
    "captcha",
    "are you a robot",
    "i'm not a robot",
    "i am not a robot",
    "verify you are human",
    "verify that you are human",
    "verify you are a human",
    "whether you are a human",
    "prove you are human",
    "human verification",
    "checking your browser",
    "checking if the site connection is secure",
    "enable javascript and cookies to continue",
    "please complete the security check",
    "unusual traffic from your computer",
    "automated spam submission",
    "request unsuccessful. incapsula",
    "attention required! | cloudflare",
)


def access_challenge_requested() -> bool:
    return os.environ.get(ACCESS_CHALLENGE_ENV) == "1"


def looks_like_access_challenge(text: str, title: str | None = None) -> bool:
    """True for a short page whose visible text or title is a bot challenge."""
    visible = re.sub(r"\s+", " ", text).strip()
    if len(visible) > MAX_CHALLENGE_CHARACTERS:
        return False
    haystack = (visible + " " + (title or "")).lower().replace("’", "'")
    return any(phrase in haystack for phrase in _PHRASES)
