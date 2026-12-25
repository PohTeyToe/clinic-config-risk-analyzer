"""The province check should not repeat what the billing check reports."""

from pathlib import Path

from src.conflict_detector import detect_conflicts
from src.models import Change, FeatureChange, load_all_clinics, load_clinic, load_feature

_ROOT = Path(__file__).resolve().parent.parent
_FIXTURES = _ROOT / "tests" / "fixtures"


def _billing_change(field: str, change_type: str, provinces: list[str]) -> FeatureChange:
    change = Change(
        dimension="billing",
        field=field,
        change_type=change_type,
        description="Billing update",
        old_value=None,
        new_value=None,
        affects_provinces=provinces,
        requires_modules=[],
        requires_integrations=[],
        breaks_templates=[],
        permission_changes=None,
    )
    return FeatureChange(name="F", description="", version="1", changes=[change])


def _types(fixture: str, feature: FeatureChange) -> list[str]:
    clinic = load_clinic(str(_FIXTURES / fixture))
    return [c.conflict_type for c in detect_conflicts([clinic], feature)[clinic.name]]


def test_modified_code_is_counted_once_whatever_the_scope():
    for provinces in (["AB"], ["all"]):
        feature = _billing_change("ab_health", "modify", provinces)
        assert _types("simple_clinic.yaml", feature) == ["breaking"]


def test_added_code_is_only_cosmetic():
    feature = _billing_change("bc_msp", "add", ["BC"])
    assert _types("bc_clinic.yaml", feature) == ["cosmetic"]


def test_unrecognised_change_type_is_still_flagged():
    feature = _billing_change("ab_health", "removed", ["AB"])
    assert _types("simple_clinic.yaml", feature) == ["breaking"]


def test_shipped_prescribing_release_counts_ab_health_once():
    clinics = load_all_clinics(str(_ROOT / "configs" / "clinics"))
    feature = load_feature(str(_ROOT / "features" / "prescribing_redesign.yaml"))
    results = detect_conflicts(clinics, feature)
    for clinic in (c for c in clinics if c.province == "AB"):
        hits = [c for c in results[clinic.name] if "'ab_health'" in c.reason]
        assert len(hits) == 1, clinic.name
