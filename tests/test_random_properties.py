"""Випадкові каталоги: властивості відповіді та порівняння з обходом залежностей (У5).

Для базових правил (лише requires і conflicts) мінімальний список деталей це
замикання бажаних деталей за залежностями (основний мануал, розділ 12), а
замовлення можливе тоді й лише тоді, коли в замиканні немає конфліктної пари.
Цей незалежний «оракул» порівнюється з результатом assemble_order.
"""
import random

import pytest

from tools.generate import generate_product

assembly = pytest.importorskip("assembly")


def closure(requires, start):
    seen = set()
    stack = list(start)
    while stack:
        part = stack.pop()
        if part in seen:
            continue
        seen.add(part)
        stack.extend(requires.get(part, []))
    return seen


def has_conflict(parts, conflicts):
    return any(a in parts and b in parts for a, b in conflicts)


@pytest.mark.parametrize("algorithm", ["tarjan", "kosaraju"])
def test_matches_closure_oracle(algorithm):
    rng = random.Random(2026)
    for _ in range(2000):
        n = rng.randint(1, 12)
        product = generate_product(n, 3, rng.randint(0, n), False, rng)
        wanted = rng.sample(product["components"], rng.randint(0, min(n, 4)))
        catalog = {"products": {"P": product}}
        result = assembly.assemble_order(catalog, "P", list(wanted), [], algorithm)
        need = closure(product["requires"], wanted)
        expected_ok = not has_conflict(need, product["conflicts"])
        assert result["ok"] == expected_ok, (product, wanted, algorithm)
        if expected_ok:
            got = set(result["requested"]) | {part for part, _ in result["added"]}
            # замкненість і нічого зайвого: список = замикання
            assert got == need, (product, wanted, algorithm)
            assert not has_conflict(got, product["conflicts"]), (product, wanted)
            # обґрунтованість: кожна додана деталь має непорожню причину
            for part, reason in result["added"]:
                assert reason, (part, product, wanted)
        else:
            assert result["explanation"], (product, wanted, algorithm)
