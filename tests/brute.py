"""Еталон для перевірки перебором (Учасник 5).

Літерал: 2*i означає x_i, 2*i + 1 означає НЕ x_i.
Клауза: кортеж (a, b, причина), як у build_clauses (encoding.py).
"""
import itertools


def literal_value(lit, assignment):
    value = assignment[lit // 2]
    return value if lit % 2 == 0 else not value


def satisfies(clauses, assignment):
    return all(literal_value(a, assignment) or literal_value(b, assignment)
               for a, b, _ in clauses)


def brute_force(n_vars, clauses):
    """Лексикографічно найменший розв'язок (False < True) або None."""
    for bits in itertools.product([False, True], repeat=n_vars):
        if satisfies(clauses, list(bits)):
            return list(bits)
    return None


def random_formula(rng, max_vars=8, max_clauses=14):
    n = rng.randint(1, max_vars)
    clauses = [(rng.randrange(2 * n), rng.randrange(2 * n), "")
               for _ in range(rng.randint(0, max_clauses))]
    return n, clauses
