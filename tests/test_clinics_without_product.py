"""Shared settings (roles, scheduling, templates) at clinics without the product."""

from __future__ import annotations

from pathlib import Path

from src.conflict_detector import detect_conflicts
from src.models import Change, FeatureChange, load_all_clinics, load_clinic, load_feature

_ROOT = Path(__file__).resolve().parent.parent
_FIXTURES = _ROOT / "tests" / "fixtures"


def _scheduling_change(modules: list[str], integrations: list[str] | None = None) -> FeatureChange:
    change = Change(
        dimension="scheduling",
        field="appointment_types",
        change_type="add",
        description="New appointment type",
        old_value=None,
        new_value="review",
        affects_provinces=["all"],
        requires_modules=modules,
        requires_integrations=integrations or [],
        breaks_templates=[],
        permission_changes=None,
    )
    return FeatureChange(name="F", description="", version="1", changes=[change])


def test_clinic_with_none_of_the_modules_is_not_breaking():
    clinic = load_clinic(str(_FIXTURES / "simple_clinic.yaml"))  # ava_scribe only
    conflicts = detect_conflicts([clinic], _scheduling_change(["autochart"]))[clinic.name]
    assert [c.conflict_type for c in conflicts] == ["behavioral"]


def test_missing_integration_does_not_matter_without_the_product():
    clinic = load_clinic(str(_FIXTURES / "simple_clinic.yaml"))
    feature = _scheduling_change(["prescribeit"], ["prescribeit"])
    conflicts = detect_conflicts([clinic], feature)[clinic.name]
    assert [c.conflict_type for c in conflicts] == ["behavioral"]


def test_clinic_with_some_of_the_modules_is_still_breaking():
    clinic = load_clinic(str(_FIXTURES / "simple_clinic.yaml"))
    feature = _scheduling_change(["ava_scribe", "autochart"])
    conflicts = detect_conflicts([clinic], feature)[clinic.name]
    assert [c.conflict_type for c in conflicts] == ["breaking"]


def test_shipped_autochart_release_does_not_force_autochart_through_shared_settings():
    clinics = load_all_clinics(str(_ROOT / "configs" / "clinics"))
    without = [c for c in clinics if "autochart" not in c.modules]
    assert without
    feature = load_feature(str(_ROOT / "features" / "autochart_v2.yaml"))
    results = detect_conflicts(without, feature)
    shared = {"templates", "role_permissions", "scheduling"}
    wrong = [
        (name, c.affected_dimension)
        for name, conflicts in results.items()
        for c in conflicts
        if "forces dependency" in c.reason and c.affected_dimension in shared
    ]
    assert wrong == []
