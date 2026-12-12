"""Справжній каталог factory.json з репозиторію (Учасник 5).

Тест не знає, які саме деталі в каталозі: він перебирає всі моделі, усі окремі
деталі та всі пари деталей і для кожного замовлення порівнює assemble_order
з незалежним обходом залежностей. Тож каталог можна змінювати, тест лишається чинним.
"""
import itertools
import os

import pytest

data_io = pytest.importorskip("data_io")
assembly = pytest.importorskip("assembly")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "factory.json")
if not os.path.exists(PATH):
    pytest.skip("у корені репозиторію немає factory.json", allow_module_level=True)


def closure(requires, start):
    seen, stack = set(), list(start)
    while stack:
        part = stack.pop()
        if part not in seen:
            seen.add(part)
            stack.extend(requires.get(part, []))
    return seen


def test_factory_catalog_is_valid():
    catalog = data_io.load_catalog(PATH)
    assert data_io.validate_catalog(catalog) == []


@pytest.mark.parametrize("algorithm", ["tarjan", "kosaraju"])
def test_every_single_part_and_pair(algorithm):
    catalog = data_io.load_catalog(PATH)
    for name, product in catalog["products"].items():
        parts = product["components"]
        orders = [[p] for p in parts] + [list(pair) for pair in itertools.combinations(parts, 2)]
        for wanted in orders:
            result = assembly.assemble_order(catalog, name, wanted, [], algorithm)
            if product.get("at_least_one"):
                continue    # з правилами «хоча б одна з двох» простий оракул не працює
            need = closure(product["requires"], wanted)
            expected_ok = not any(a in need and b in need for a, b in product["conflicts"])
            assert result["ok"] == expected_ok, (name, wanted, algorithm)
            if expected_ok:
                got = set(result["requested"]) | {p for p, _ in result["added"]}
                assert got == need, (name, wanted, algorithm)
            else:
                assert result["explanation"], (name, wanted, algorithm)


def test_every_conflict_pair_is_rejected():
    """Якщо клієнт прямо замовив обидві несумісні деталі, відповідь завжди «неможливо»."""
    catalog = data_io.load_catalog(PATH)
    for name, product in catalog["products"].items():
        for a, b in product["conflicts"]:
            result = assembly.assemble_order(catalog, name, [a, b], [], "tarjan")
            assert not result["ok"], (name, a, b)
