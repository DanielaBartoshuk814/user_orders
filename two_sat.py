"""Ці функції створені для перевірки виконуваності збірки замовлення"""

from scc import kosaraju, tarjan

def conflicting_variables(n: int, components: list[int]) -> list[int]:
    """ Функція перевіряє, чи не входять літерал і його заперечення водночас до однієї компоненти зв'язності.
    >>> conflicting_variables(2, [1, 0, 2, 2])
    [1]
    >>> conflicting_variables(0, [])
    []
    """
    answer = []
    for el in range(n):
        if components[el * 2] == components[el * 2 + 1]:
            answer.append(el)
    return answer

def assignment_from_components(n: int, components: list[int]) -> list[bool]:
    """Функція повертає список, де кожній деталі відповідає значення:
    True - ця деталь потрібна для нашого замовлення
    False - ця деталь не потрібна
    >>> assignment_from_components(2, [1, 0, 0, 1])
    [True, False]
    >>> assignment_from_components(6, [7, 6, 8, 5, 10, 4, 9, 3, 2, 11, 1, 0])
    [True, True, True, True, False, True]
    """
    answer = []
    for el in range(n):
        if components[el * 2] > components[el * 2 + 1]:
            answer.append(True)
        else:
            answer.append(False)
    return answer

def solve_2sat(n: int, graph: list, algorithm="tarjan") -> tuple:
    """Функція перевіряє виконуваність формули 2-SAT на заданому графі за допомогою алгоритму Косараджу або Тар'ян
    Якщо:
    виконувана: поверне кортеж (значення true і false, які означають чи беремо деталь чи ні; компоненти зв'язності)
    не виконувана: поверне кортеж (None, компоненти зв'язності)
    >>> solve_2sat(6, [[2], [0], [4, 6], [1], [9], [3], [], [3], [5], [], [], []], "tarjan")
    ([True, True, True, True, False, True], [7, 6, 8, 5, 10, 4, 9, 3, 2, 11, 1, 0])
    >>> solve_2sat(1, [[1], [0]], "kosaraju")
    (None, [0, 0])
    """
    if algorithm == "kosaraju":
        components = kosaraju(graph)
    else:
        components = tarjan(graph)
    part_1 = conflicting_variables(n, components)
    if part_1 == []:
        part_2 = assignment_from_components(n, components)
        return (part_2, components)
    else:
        return (None, components)


if __name__ == "__main__":
    import doctest
    doctest.testmod()
