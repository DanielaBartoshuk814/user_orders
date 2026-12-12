"""Косараджу і Тарджан: однакове розбиття на ССЗ і топологічна нумерація (У5).

Контракт (основний мануал, розділ 15): scc.kosaraju(graph) і scc.tarjan(graph)
повертають list[int] номерів ССЗ у топологічному порядку.
"""
import random

import pytest

scc = pytest.importorskip("scc")


def partition(comp):
    groups = {}
    for vertex, number in enumerate(comp):
        groups.setdefault(number, set()).add(vertex)
    return {frozenset(group) for group in groups.values()}


def random_graph(rng, max_vertices=12):
    n = rng.randint(1, max_vertices)
    adj = [[] for _ in range(n)]
    for _ in range(rng.randint(0, 3 * n)):
        adj[rng.randrange(n)].append(rng.randrange(n))
    return adj


KNOWN = [[1], [2], [0, 3], [4], [5, 6], [3], []]   # ССЗ: {0,1,2}, {3,4,5}, {6}


@pytest.mark.parametrize("algorithm", ["kosaraju", "tarjan"])
def test_known_graph(algorithm):
    comp = getattr(scc, algorithm)(KNOWN)
    assert partition(comp) == {frozenset({0, 1, 2}), frozenset({3, 4, 5}), frozenset({6})}
    assert comp[0] == comp[1] == comp[2] < comp[3] == comp[4] == comp[5] < comp[6]


def test_both_algorithms_give_same_partition():
    rng = random.Random(2026)
    for _ in range(1000):
        adj = random_graph(rng)
        assert partition(scc.kosaraju(adj)) == partition(scc.tarjan(adj)), adj


@pytest.mark.parametrize("algorithm", ["kosaraju", "tarjan"])
def test_edges_go_forward_in_topological_order(algorithm):
    """Властивість 7: для кожного ребра u -> v виконується comp[u] <= comp[v]."""
    rng = random.Random(5)
    for _ in range(1000):
        adj = random_graph(rng)
        comp = getattr(scc, algorithm)(adj)
        for u, neighbours in enumerate(adj):
            for v in neighbours:
                assert comp[u] <= comp[v], (adj, algorithm, u, v)
