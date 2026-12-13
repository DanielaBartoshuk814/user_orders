"""Перевірки збірки мінімального набору та пояснення відмов (учасник 4)."""

import pytest

assembly = pytest.importorskip("assembly")


CATALOG = {"products": {"Barista Pro": {
    "components": ["cappuccinator", "milk_tank", "extra_heater",
                   "cleaning_channel", "big_water_tank", "touch_display"],
    "requires": {"cappuccinator": ["milk_tank"],
                 "milk_tank": ["extra_heater", "cleaning_channel"]},
    "conflicts": [["big_water_tank", "extra_heater"]],
    "at_least_one": [],
}}}


def test_minimal_list_has_no_extra_parts():
    result = assembly.assemble_order(CATALOG, "Barista Pro", ["cappuccinator"], [])

    assert result["ok"]
    added = {name for name, _ in result["added"]}
    assert added == {"milk_tank", "extra_heater", "cleaning_channel"}
    assert "touch_display" not in added


def test_impossible_order_is_explained():
    result = assembly.assemble_order(
        CATALOG, "Barista Pro", ["cappuccinator", "big_water_tank"], []
    )

    assert not result["ok"]
    assert result["explanation"]
    assert any("несуміс" in line for line in result["explanation"])


def test_wanted_and_forbidden_same_part_is_impossible():
    result = assembly.assemble_order(
        CATALOG, "Barista Pro", ["touch_display"], ["touch_display"]
    )

    assert not result["ok"]
    assert result["explanation"]
