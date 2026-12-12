"""Великі дані: відповідь відома за побудовою (У5).

Усі тести повільні: позначка slow дозволяє пропускати їх у щоденній роботі
(python -m pytest -m "not slow"). У тестах перевіряємо правильність, а час
міряємо окремо в tools/benchmark.py і показуємо у звіті.
"""
import json

import pytest

from tools.generate import build_catalog, generate_shape

assembly = pytest.importorskip("assembly")

N = 100_000
pytestmark = pytest.mark.slow


def run(product, wanted, algorithm="tarjan"):
    return assembly.assemble_order(build_catalog(product), "P", list(wanted), [], algorithm)


def parts_of(result):
    return set(result["requested"]) | {part for part, _ in result["added"]}


@pytest.mark.parametrize("algorithm", ["tarjan", "kosaraju"])
def test_long_chain_without_recursion_error(algorithm):
    """Випадок 17: ланцюг зі 100 000 деталей, без RecursionError."""
    result = run(generate_shape("chain", N), ["part_0"], algorithm)
    assert result["ok"] and len(result["added"]) == N - 1


def test_star():
    product = generate_shape("star", N)
    result = run(product, ["hub"])
    assert result["ok"] and len(parts_of(result)) == N + 1
    leaf = run(product, ["part_7"])
    assert leaf["ok"] and parts_of(leaf) == {"part_7"}


def test_cycle():
    result = run(generate_shape("cycle", N), ["part_5"])
    assert result["ok"] and len(parts_of(result)) == N


def test_chain_with_conflict_between_ends():
    product = generate_shape("chain", N)
    product["conflicts"] = [["part_0", f"part_{N - 1}"]]
    result = run(product, ["part_0"])
    assert not result["ok"] and result["explanation"]


def test_many_conflicts():
    names = [f"part_{i}" for i in range(N)]
    product = {"components": names, "requires": {},
               "conflicts": [[names[i], names[i + 1]] for i in range(N - 1)],
               "at_least_one": []}
    assert run(product, names[0::2])["ok"]
    assert not run(product, names)["ok"]


def test_big_chain_through_cli(tmp_path, capsys):
    """Увесь шлях: JSON-файл -> main(argv) -> відповідь у JSON."""
    main_module = pytest.importorskip("main")
    pytest.importorskip("assembly")   # main.py без assembly.py завжди повертає 2
    path = tmp_path / "big.json"
    path.write_text(json.dumps(build_catalog(generate_shape("chain", N))), encoding="utf-8")
    code = main_module.main(["--data", str(path), "--product", "P", "--add", "part_0", "--json"])
    result = json.loads(capsys.readouterr().out)
    assert code == 0 and result["ok"] and len(result["added"]) == N - 1
