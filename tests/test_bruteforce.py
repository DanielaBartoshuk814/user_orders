"""Перевірка перебором: 2-SAT проти повного перебору (Учасник 5).

Модулі graph, two_sat, assembly пишуть У2, У3, У4. Поки їх немає в
репозиторії, тести пропускаються. Коли всі модулі злито в main, рядки
importorskip можна прибрати, щоб відсутній модуль давав червоний тест.
"""
import random

import pytest

from brute import brute_force, random_formula, satisfies

graph_mod = pytest.importorskip("graph")
two_sat = pytest.importorskip("two_sat")
assembly = pytest.importorskip("assembly")

ITERATIONS = 3000


def test_satisfiability_and_assignment():
    """Властивості 1-3: висновок збігається з перебором, присвоєння задовольняє
    кожну клаузу, Косараджу і Тарджан дають однаковий висновок."""
    rng = random.Random(2026)
    for _ in range(ITERATIONS):
        n, clauses = random_formula(rng)
        expected = brute_force(n, clauses)
        graph, _ = graph_mod.build_implication_graph(n, clauses)
        for algorithm in ("kosaraju", "tarjan"):
            assignment, _ = two_sat.solve_2sat(n, graph, algorithm)
            assert (assignment is None) == (expected is None), (n, clauses, algorithm)
            if assignment is not None:
                assert satisfies(clauses, assignment), (n, clauses, algorithm)


def test_minimal_is_lexicographically_smallest():
    """Властивість 4: мінімальне присвоєння = лексикографічно найменше з перебору."""
    rng = random.Random(7)
    for _ in range(ITERATIONS):
        n, clauses = random_formula(rng)
        expected = brute_force(n, clauses)
        if expected is None:
            continue
        graph, _ = graph_mod.build_implication_graph(n, clauses)
        assignment, _ = assembly.minimal_assignment(n, graph, [])
        assert assignment == expected, (n, clauses)


def test_implication_graph_is_symmetric():
    """Властивість 6: якщо є ребро u -> v, то є і ребро НЕ v -> НЕ u."""
    rng = random.Random(11)
    for _ in range(ITERATIONS):
        n, clauses = random_formula(rng)
        graph, _ = graph_mod.build_implication_graph(n, clauses)
        for u in range(2 * n):
            for v in graph[u]:
                assert (u ^ 1) in graph[v ^ 1], (n, clauses, u, v)
