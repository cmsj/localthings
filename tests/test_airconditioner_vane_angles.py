"""Fixed vane angles on /wind/oscillation/vs/0 (issue #929,
TP1X_DA-AC-RAC-01011)."""

import pytest

from custom_components.localthings.registry.adapter import flatten
from custom_components.localthings.registry.by_type import resolve
from custom_components.localthings.registry.capabilities import airconditioner
from custom_components.localthings.registry.discovery import discover
from custom_components.localthings.registry.entities import SelectDesc
from tests.conftest import _load_device

NAME = "airconditioner_tp1x_rac_01011_aimotionwind"
DEVICE_TYPES = ("oic.wk.d", "oic.d.airconditioner")
HREF = "/wind/oscillation/vs/0"


def _desc(axis) -> SelectDesc:
    desc = next(d for d in airconditioner.WIND_OSCILLATION.entities if d.key == f"{axis}_angle")
    assert isinstance(desc, SelectDesc)
    return desc


def _discover(resources, log=None):
    reg = resolve(resources, device_types=DEVICE_TYPES)
    assert reg is not None and reg.name == "airconditioner"
    return discover(resources, reg.capabilities, reg.pattern_capabilities, log=log)


def test_binds_everything():
    unbound = []
    _discover(_load_device(NAME), log=unbound.append)
    assert unbound == []


def test_selects_read_each_axis_and_the_devices_own_options():
    resources = _load_device(NAME)
    bound = _discover(resources)
    state = flatten(bound, resources)

    assert (state["vertical_angle"], state["horizontal_angle"]) == ("4", "3")
    selects = {b.desc.key: b.desc for b in bound if b.href == HREF}
    assert selects["vertical_angle"].options_field == "supportedVerticalAngle"
    assert selects["horizontal_angle"].options_field == "supportedHorizontalAngle"


@pytest.mark.parametrize("axis", ["vertical", "horizontal"])
def test_an_angle_write_fixes_its_own_axis_only(axis):
    write = _desc(axis).write_fn
    assert write is not None

    assert write("2", _load_device(NAME)[HREF]) == (
        ["wind", "oscillation", "vs", "0"],
        {axis: "Fix", f"{axis}Angle": "2"},
    )


def test_an_angle_the_unit_does_not_list_is_not_written():
    write = _desc("horizontal").write_fn
    assert write is not None

    # supportedHorizontalAngle stops at 5, though the vertical axis has a 6th.
    assert write("6", _load_device(NAME)[HREF]) is None


def test_a_board_without_angles_gets_no_select():
    exists = _desc("vertical").exists_fn
    assert exists is not None

    assert exists({"vertical": "Fix", "supportedVertical": ["Swing", "Fix"]}, {}) is False
    assert exists(_load_device(NAME)[HREF], {}) is True
