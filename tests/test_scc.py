"""Tests"""

import random
from scc import kosaraju, tarjan

def reachable(graph: list[list[int]], start: int) -> set[int]:
    """Функція повертає множину вершин графа, до яких можна потрапити із початкової вершини.
    """
    visited = {start}
    stack = [start] #у цій змінній зберігатимемо вершини, сусідів яких ми ще не перевірили
    while stack:
        u = stack.pop() #беремо останню вершину зі стеку - будемо перевіряти її сусідів
        for vershyna in graph[u]: #перевіряємо кожного сусіда обраної вершини
            if vershyna not in visited:
                visited.add(vershyna)
                stack.append(vershyna) #додаємо у стек щоб потім переглянути ще й усіх її сусідів
    return visited


def reach_plain_reversed(graph: list[list[int]]) -> list[list[bool]]:
    """Перевірка сильної зв'язності графа (для малих графів). Повертає список з булевих значень,
    які означають досяжність або недосяжність однієї вершини з іншої та навпаки.
    """
    reach = [reachable(graph, u) for u in range(len(graph))]
    return [[(v in reach[u]) and (u in reach[v]) for v in range(len(graph))] for u in range(len(graph))] #пеервірка чи є зв'язки u->v та v->u


def test_1():
    """Створює 500 випадкових графів та перевіряє алгоритми Косараджу і Тар'ян з результатами функції reach_plain_reversed.
    """
    random.seed(11) #фіксує набір випадкових графів, які будемо отримувати
    for _ in range(500):
        n = random.randint(1, 12)
        graph = [[random.randrange(n) for _ in range(random.randint(0, 3))] for _ in range(n)]
        expected = reach_plain_reversed(graph)
        for algorithm in (kosaraju, tarjan):
            components = algorithm(graph)
            for u in range(n):
                for v in range(n):
                    assert (components[u] == components[v]) == expected[u][v] #якщо не виконається, то видасть помилку AssertionError
            for u in range(n):
                for v in graph[u]:
                    assert components[u] <= components[v]


def test_2():
    """Перевіряє чи не видасть RecursionError граф з 200 000 вершин,
    у якому всього 1 компонента зв'язності.
    """
    n = 200_000
    graph = [[i + 1] for i in range(n - 1)] + [[0]]
    assert len(set(kosaraju(graph))) == 1
    assert len(set(tarjan(graph))) == 1


def test_3():
    """перевірка на порожньому графі.
    """
    assert kosaraju([]) == []
    assert tarjan([]) == []


def test_4():
    """Перевірка на графі [[0]].
    """
    assert kosaraju([[0]]) == [0]
    assert tarjan([[0]]) == [0]


def test_5():
    """Граф без ребер (кожна вершина має бути окремою компонентою).
    """
    graph = [[] for _ in range(5)]
    assert len(set(kosaraju(graph))) == 5
    assert len(set(tarjan(graph))) == 5
