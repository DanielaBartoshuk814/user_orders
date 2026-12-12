"""Інтеграційні тести: вся програма через main(argv) з реальними файлами (У5 + У1).

Використовуємо вбудовані фікстури pytest: tmp_path (тимчасова папка) і
capsys (перехоплює те, що програма надрукувала).
Коди виходу: 0 можна зібрати, 1 неможливо, 2 помилка вводу або даних.
"""
import json

import pytest

main_module = pytest.importorskip("main")
main = main_module.main
# main.py сам імпортує assembly у try/except: без нього будь-яке коректне
# замовлення дає код 2. Тому цей файл пропускаємо, поки assembly.py немає в репозиторії.
pytest.importorskip("assembly")

FACTORY = {"products": {
    "Barista Pro": {
        "components": ["cappuccinator", "milk_tank", "extra_heater",
                       "cleaning_channel", "big_water_tank", "touch_display"],
        "requires": {"cappuccinator": ["milk_tank"],
                     "milk_tank": ["extra_heater", "cleaning_channel"]},
        "conflicts": [["big_water_tank", "extra_heater"]]},
    "Espresso Mini": {
        "components": ["grinder", "steam_wand", "cup_warmer"],
        "requires": {"steam_wand": ["cup_warmer"]},
        "conflicts": []}}}


def make_file(tmp_path, data, name="factory.json"):
    path = tmp_path / name
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return str(path)


def base(tmp_path, *extra):
    return ["--data", make_file(tmp_path, FACTORY), *extra]


def test_possible_order(tmp_path, capsys):
    code = main(base(tmp_path, "--product", "Barista Pro", "--add", "cappuccinator"))
    out = capsys.readouterr().out
    assert code == 0
    assert "milk_tank" in out and "extra_heater" in out and "cleaning_channel" in out
    assert "touch_display" not in out


def test_impossible_order_has_exit_code_1(tmp_path):
    args = base(tmp_path, "--product", "Barista Pro", "--add", "milk_tank", "big_water_tank")
    assert main(args) == 1


def test_json_output_possible(tmp_path, capsys):
    main(base(tmp_path, "--product", "Barista Pro", "--add", "cappuccinator", "--json"))
    result = json.loads(capsys.readouterr().out)
    assert result["ok"] is True
    assert {part for part, _ in result["added"]} == {"milk_tank", "extra_heater",
                                                     "cleaning_channel"}


def test_json_output_impossible(tmp_path, capsys):
    main(base(tmp_path, "--product", "Barista Pro", "--add", "cappuccinator",
              "big_water_tank", "--json"))
    result = json.loads(capsys.readouterr().out)
    assert result["ok"] is False and result["explanation"]


def test_without_option(tmp_path):
    """Випадок 9: залежність вимагає деталь, яку клієнт не хоче."""
    args = base(tmp_path, "--product", "Barista Pro", "--add", "cappuccinator",
                "--without", "extra_heater")
    assert main(args) == 1


def test_order_from_file(tmp_path):
    order = {"product": "Barista Pro", "add": ["cappuccinator"], "without": ["touch_display"]}
    order_path = make_file(tmp_path, order, "order.json")
    assert main(base(tmp_path, "--order", order_path)) == 0


@pytest.mark.parametrize("add, expected_code", [
    (["cappuccinator"], 0),
    (["cappuccinator", "big_water_tank"], 1),
])
def test_both_algorithms_give_same_exit_code(tmp_path, add, expected_code):
    for algorithm in ("tarjan", "kosaraju"):
        args = base(tmp_path, "--product", "Barista Pro", "--add", *add,
                    "--algorithm", algorithm)
        assert main(args) == expected_code, algorithm


def test_list_option(tmp_path, capsys):
    assert main(base(tmp_path, "--list")) == 0
    out = capsys.readouterr().out
    assert "Barista Pro" in out and "Espresso Mini" in out


def test_dot_export(tmp_path):
    """--dot необов'язковий (бонус У2/У1): якщо його ще немає в main.py, тест пропускається."""
    try:
        main_module.parse_args(["--data", "x.json", "--dot", "x.dot"])
    except SystemExit:
        pytest.skip("--dot ще не реалізовано в main.py")
    dot_path = tmp_path / "graph.dot"
    args = base(tmp_path, "--product", "Barista Pro", "--add", "cappuccinator",
                "--dot", str(dot_path))
    assert main(args) == 0
    assert "digraph" in dot_path.read_text(encoding="utf-8")


def test_help_exits_with_zero(capsys):
    with pytest.raises(SystemExit) as info:
        main(["--help"])
    assert info.value.code == 0


def test_missing_data_argument_exits_with_2():
    with pytest.raises(SystemExit) as info:
        main(["--product", "X"])
    assert info.value.code == 2


# ---- випадки 13 і 14: помилки даних дають код 2 і зрозуміле повідомлення, без traceback

def assert_data_error(code, capsys):
    err = capsys.readouterr().err
    assert code == 2
    assert err.strip() and "Traceback" not in err


def test_broken_json(tmp_path, capsys):
    path = tmp_path / "bad.json"
    path.write_text("{ broken", encoding="utf-8")
    code = main(["--data", str(path), "--product", "X"])
    assert code == 2
    assert "JSON" in capsys.readouterr().err


def test_file_not_found(tmp_path, capsys):
    assert_data_error(main(["--data", str(tmp_path / "none.json"), "--product", "X"]), capsys)


def test_missing_products_key(tmp_path, capsys):
    path = make_file(tmp_path, {"items": {}}, "nokey.json")
    assert_data_error(main(["--data", path, "--product", "X"]), capsys)


def test_unknown_product(tmp_path, capsys):
    code = main(base(tmp_path, "--product", "Barista", "--add", "grinder"))
    assert_data_error(code, capsys)


def test_unknown_component(tmp_path, capsys):
    code = main(base(tmp_path, "--product", "Barista Pro", "--add", "laser"))
    assert_data_error(code, capsys)


def test_requires_unknown_component_is_data_error(tmp_path, capsys):
    broken = {"products": {"P": {"components": ["a"], "requires": {"a": ["laser"]},
                                 "conflicts": []}}}
    path = make_file(tmp_path, broken, "unknown_dep.json")
    assert_data_error(main(["--data", path, "--product", "P", "--add", "a"]), capsys)


def test_conflict_must_have_two_parts(tmp_path, capsys):
    broken = {"products": {"P": {"components": ["a"], "requires": {}, "conflicts": [["a"]]}}}
    path = make_file(tmp_path, broken, "bad_conflict.json")
    assert_data_error(main(["--data", path, "--product", "P", "--add", "a"]), capsys)


# ---- поведінка argparse у main.py (У1): взаємовиключні параметри, --list --json

def test_order_file_cannot_be_combined_with_add(tmp_path):
    order_path = make_file(tmp_path, {"product": "Barista Pro"}, "order.json")
    with pytest.raises(SystemExit) as info:
        main(base(tmp_path, "--order", order_path, "--add", "cappuccinator"))
    assert info.value.code == 2


def test_product_or_order_is_required(tmp_path, capsys):
    code = main(base(tmp_path, "--add", "cappuccinator"))
    assert code == 2
    assert "--product" in capsys.readouterr().err


def test_list_as_json(tmp_path, capsys):
    assert main(base(tmp_path, "--list", "--json")) == 0
    catalog = json.loads(capsys.readouterr().out)
    assert set(catalog["products"]) == {"Barista Pro", "Espresso Mini"}
