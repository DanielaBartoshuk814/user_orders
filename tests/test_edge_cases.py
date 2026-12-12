"""Крайні випадки (основний мануал, розділ 19, таблиця з 18 випадків) (У5).

Випадки 13 і 14 (помилки даних, код 2) перевіряються в test_integration.py,
випадок 17 (ланцюг з 100 000 деталей) в test_large.py.
"""
import pytest

assembly = pytest.importorskip("assembly")


def catalog(components, requires=None, conflicts=None):
    return {"products": {"P": {"components": components,
                               "requires": requires or {},
                               "conflicts": conflicts or [],
                               "at_least_one": []}}}


def run(cat, wanted, forbidden=(), algorithm="tarjan"):
    return assembly.assemble_order(cat, "P", list(wanted), list(forbidden), algorithm)


def parts_of(result):
    return set(result["requested"]) | {part for part, _ in result["added"]}


MILK = ["m", "h", "c", "w"]
CASES = [
    # (назва, деталі, залежності, конфлікти, бажані, без, очікуване ok, очікувані деталі)
    ("1 порожнє замовлення", ["a"], {}, [], [], [], True, set()),
    ("2 деталь без залежностей", ["a", "b"], {}, [], ["a"], [], True, {"a"}),
    ("3 ланцюг A-B-C-D", ["a", "b", "c", "d"], {"a": ["b"], "b": ["c"], "c": ["d"]}, [],
     ["a"], [], True, {"a", "b", "c", "d"}),
    ("4 цикл A<->B", ["a", "b"], {"a": ["b"], "b": ["a"]}, [], ["a"], [], True, {"a", "b"}),
    ("5 самозалежність", ["a"], {"a": ["a"]}, [], ["a"], [], True, {"a"}),
    ("6 самоконфлікт, деталь замовлена", ["a"], {}, [["a", "a"]], ["a"], [], False, None),
    ("7 хоче і не хоче", ["a"], {}, [], ["a"], ["a"], False, None),
    ("8 A потребує B і C, а B конфліктує з C", ["a", "b", "c"], {"a": ["b", "c"]},
     [["b", "c"]], ["a"], [], False, None),
    ("9 залежність вимагає деталь з without", ["a", "b"], {"a": ["b"]}, [], ["a"], ["b"],
     False, None),
    ("10 несумісні, але замовлено одну", ["a", "b"], {}, [["a", "b"]], ["a"], [], True, {"a"}),
    ("11 вільна деталь не додається", ["a", "display"], {}, [], ["a"], [], True, {"a"}),
    ("12 дублікат у замовленні", ["a"], {}, [], ["a", "a"], [], True, {"a"}),
    ("15 товар без додаткових деталей", [], {}, [], [], [], True, set()),
    ("16 пробіли і кирилиця", ["молочний резервуар", "тен додатковий", "канал промивання"],
     {"молочний резервуар": ["тен додатковий", "канал промивання"]}, [],
     ["молочний резервуар"], [], True,
     {"молочний резервуар", "тен додатковий", "канал промивання"}),
    ("замовлення 1 з мануалу", MILK, {"m": ["h", "c"]}, [["w", "h"]], ["m"], [], True,
     {"m", "h", "c"}),
    ("замовлення 2 з мануалу (транзитивний конфлікт)", MILK, {"m": ["h", "c"]},
     [["w", "h"]], ["m", "w"], [], False, None),
    ("конфліктні залежності, але A не замовлено", ["a", "b", "c"], {"a": ["b", "c"]},
     [["b", "c"]], ["b"], [], True, {"b"}),
]


@pytest.mark.parametrize("algorithm", ["tarjan", "kosaraju"])
@pytest.mark.parametrize("name, components, requires, conflicts, wanted, forbidden, ok, parts",
                         CASES, ids=[case[0] for case in CASES])
def test_special_cases(name, components, requires, conflicts, wanted, forbidden, ok, parts,
                       algorithm):
    result = run(catalog(components, requires, conflicts), wanted, forbidden, algorithm)
    assert result["ok"] == ok, name
    if ok:
        assert parts_of(result) == parts, name
    else:
        assert result["explanation"], name


def test_want_and_not_want_explanation_has_two_lines():
    """Випадок 7: пояснення з двох рядків (основний мануал, розділ 19)."""
    result = run(catalog(["a"]), ["a"], ["a"])
    assert not result["ok"]
    assert len(result["explanation"]) >= 2


def test_both_algorithms_agree_on_every_case():
    """Випадок 18: Косараджу і Тарджан дають однаковий висновок на тих самих даних."""
    for name, components, requires, conflicts, wanted, forbidden, _, _ in CASES:
        cat = catalog(components, requires, conflicts)
        assert (run(cat, wanted, forbidden, "kosaraju")["ok"]
                == run(cat, wanted, forbidden, "tarjan")["ok"]), name


def test_client_list_is_not_modified():
    wanted = ["a", "a"]
    forbidden = []
    run(catalog(["a"]), wanted, forbidden)
    assert wanted == ["a", "a"] and forbidden == []
