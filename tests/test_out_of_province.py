"""Clinics outside a change's provinces do not need what the change requires."""

from pathlib import Path

import pytest
import yaml

from src.conflict_detector import detect_conflicts
from src.models import Change, FeatureChange, load_all_clinics, load_clinic, load_feature

_ROOT = Path(__file__).resolve().parent.parent
_FIXTURES = _ROOT / "tests" / "fixtures"


def _netcare_change(provinces: list[str]) -> FeatureChange:
    change = Change(
        dimension="integrations",
        field="netcare",
        change_type="modify",
        description="Netcare update",
        old_value=None,
        new_value=None,
        affects_provinces=provinces,
        requires_modules=["autochart"],
        requires_integrations=["netcare"],
        breaks_templates=[],
        permission_changes=None,
    )
    return FeatureChange(name="F", description="", version="1", changes=[change])


def _types(provinces: list[str]) -> list[str]:
    # BC clinic with autochart and no netcare.
    clinic = load_clinic(str(_FIXTURES / "bc_clinic.yaml"))
    results = detect_conflicts([clinic], _netcare_change(provinces))
    return [c.conflict_type for c in results[clinic.name]]


def test_out_of_province_clinic_only_gets_the_scope_note():
    assert _types(["AB"]) == ["behavioral"]


def test_in_province_clinic_missing_the_integration_is_still_breaking():
    assert _types(["BC"]) == ["breaking"]
    assert _types(["all"]) == ["breaking"]


def test_shipped_netcare_change_is_not_breaking_outside_alberta():
    clinics = load_all_clinics(str(_ROOT / "configs" / "clinics"))
    outside = [c for c in clinics if c.province != "AB"]
    feature = load_feature(str(_ROOT / "features" / "prescribing_redesign.yaml"))
    feature.changes = [c for c in feature.changes if c.field == "netcare"]
    results = detect_conflicts(outside, feature)
    assert len(results) == len(outside) > 0
    for conflicts in results.values():
        assert [c.conflict_type for c in conflicts] == ["behavioral"]


def test_out_of_province_clinic_is_still_warned_about_its_templates():
    feature = _netcare_change(["AB"])
    feature.changes[0].breaks_templates = ["walkin_visit"]
    clinic = load_clinic(str(_FIXTURES / "bc_clinic.yaml"))
    conflicts = detect_conflicts([clinic], feature)[clinic.name]
    assert [c.conflict_type for c in conflicts] == ["behavioral", "breaking"]


@pytest.mark.parametrize("scope", ["All", ["Alberta"], ["AB, BC"], []])
def test_unknown_or_empty_province_scope_is_rejected(tmp_path, scope):
    change = {"dimension": "billing", "affects_provinces": scope}
    path = tmp_path / "feature.yaml"
    path.write_text(yaml.safe_dump({"name": "F", "changes": [change]}), encoding="utf-8")
    with pytest.raises(ValueError, match="affects_provinces"):
        load_feature(str(path))


def test_out_of_province_clinic_using_the_integration_is_still_breaking():
    feature = _netcare_change(["AB"])
    feature.changes[0].requires_integrations = ["netcare", "prescribeit"]
    clinic = load_clinic(str(_FIXTURES / "bc_clinic.yaml"))
    clinic.integrations.append("netcare")
    conflicts = detect_conflicts([clinic], feature)[clinic.name]
    assert [c.conflict_type for c in conflicts] == ["behavioral", "breaking"]


def test_unknown_clinic_province_is_rejected(tmp_path):
    path = tmp_path / "clinic.yaml"
    path.write_text("name: X\nprovince: Alberta\nclinic_type: solo\n", encoding="utf-8")
    with pytest.raises(ValueError, match="province"):
        load_clinic(str(path))
