import itertools

import pytest
from pydantic import ValidationError

from pib.application.capabilities import FLAGS, CapabilityPatch, CapabilitySettings


def test_default_off_and_independent_boolean_values():
    assert all(getattr(CapabilitySettings(), key) is False for key in FLAGS)
    for values in itertools.product((False, True), repeat=len(FLAGS)):
        settings = CapabilitySettings(**dict(zip(FLAGS, values, strict=True)))
        assert tuple(getattr(settings, key) for key in FLAGS) == values


@pytest.mark.parametrize("value", [None, 0, 1, "true", "false", [], {}])
@pytest.mark.parametrize("key", FLAGS)
def test_partial_updates_reject_non_booleans(key, value):
    with pytest.raises(ValidationError):
        CapabilityPatch.model_validate({"expected_version": 0, key: value})


def test_patch_is_closed_nonempty_and_preserves_unspecified_fields():
    patch = CapabilityPatch(expected_version=0, enable_brief_composition=True)
    assert patch.model_dump(exclude_unset=True) == {
        "expected_version": 0,
        "enable_brief_composition": True,
    }
    for value in (
        {"expected_version": 0},
        {"expected_version": True},
        {"expected_version": 0, "unknown": True},
    ):
        with pytest.raises(ValidationError):
            CapabilityPatch.model_validate(value)
