import random
from encoding import positive, negate, negative, var_of, build_clauses, make_index
from graph import build_implication_graph, transpose

def test_literal_encoding():
    for i in range(100):
        assert negate(positive(i)) == negative(i)
        assert negate(negative(i)) == positive(i)
        assert var_of(negative(i)) == var_of(positive(i)) == i
def test_requires_and_conflict():
    product = {
        "components": ["a", "b"],
        "requires": {"a": ["b"]},
        "conflicts": [["a", "b"]],
        "at_least_one": []
    }
    clauses = build_clauses(product, make_index(product["components"]), [], [])
    pairs = {(a, b) for a, b, _ in clauses}
    assert (negative(0), positive(1)) in pairs
    assert (negative(0), negative(1)) in pairs
def test_graph_is_skew_symmetric():
    random.seed(7)
    for _ in range(500):
        n = random.randint(1, 10)
        clauses = [(random.randrange(2*n), random.randrange(2*n), "") for _ in range(random.randint(0, 20))]
        graph, _ = build_implication_graph(n, clauses)
        edges = {(u, v) for u in range(2*n) for v in graph[u]}
        for u, v in edges:
            assert (negate(v), negate(u)) in edges
def test_transpose_twice_is_identity():
    graph = [[1, 2], [2], [0], []]
    back = transpose(transpose(graph))
    assert [sorted(x) for x in graph] == [sorted(x) for x in back]


def test_graph_to_dot_is_valid_digraph():
    from graph import graph_to_dot
    names = ["a", 'b "pro"']
    graph = [[2], [], [], [1]]                 # a -> b, НЕ b -> НЕ a
    text = graph_to_dot(graph, names)
    assert text.startswith("digraph implications {") and text.endswith("}")
    assert '"a" -> "b \\"pro\\"";' in text
    assert '"НЕ b \\"pro\\"" -> "НЕ a";' in text


def test_dot_keeps_isolated_vertices_and_duplicate_labels():
    from graph import graph_to_dot
    text = graph_to_dot([[], [], [], []], ["A", "НЕ A"])
    assert text.count("[label=") == 4
    assert 'v1 [label="НЕ A"]' in text and 'v2 [label="НЕ A"]' in text
