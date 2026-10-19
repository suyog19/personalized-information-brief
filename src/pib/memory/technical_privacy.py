"""Conservative technical secret/card guard, not a semantic privacy classifier.

A separate semantic privacy reviewer is still mandatory for accepting narratives.
Never log or echo the candidate text on rejection.
"""

from __future__ import annotations

import re

_CARD_CANDIDATE = re.compile(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)")
_SECRET_ASSIGNMENT = re.compile(
    r"(?i)\b(?:password|passwd|api[_ -]?key|access[_ -]?token|secret|cvv|cvc|otp)\s*[:=]\s*\S+"
)
_PEM_HEADER = re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")


def _luhn(number: str) -> bool:
    total = 0
    digits = [int(c) for c in number]
    for index, digit in enumerate(reversed(digits)):
        if index % 2:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0


def contains_obvious_credential_data(text: str) -> bool:
    return bool(_SECRET_ASSIGNMENT.search(text) or _PEM_HEADER.search(text))


def contains_obvious_secret_or_payment_data(text: str) -> bool:
    if contains_obvious_credential_data(text):
        return True
    for match in _CARD_CANDIDATE.finditer(text):
        digits = re.sub(r"\D", "", match.group())
        if 13 <= len(digits) <= 19 and _luhn(digits):
            return True
    return False
