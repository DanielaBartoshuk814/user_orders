"""
пошук усіх способів виправити замовлення, знявши одну умову
для цього використовуємо мультисорс BFS, з декількох вершин одночасно,
та не видаляємо чисто по одному побажанню клієнта перебором шукаючи що саме
є джерелом конфлікту
"""

from collections import deque

from encoding import build_clauses, negative, positive
from graph import build_implication_graph
from two_sat import solve_2sat


def conflict_sources(graph, wishes):
    """BFS від усіх побажань клієнта. повертає джерела двох протилежних наслідків."""
    origin = {lit: lit for lit in wishes}
    queue = deque(origin)
    while queue:
        u = queue.popleft()
        if (u ^ 1) in origin:
            return {origin[u], origin[u ^ 1]}
        for v in graph[u]:
            if v not in origin:
                origin[v] = origin[u]
                queue.append(v)
    return set()


def suggest_changes(product, index, wanted, forbidden, algorithm):
    """для відхиленого замовлення перевіряє максимум двох кандидатів"""
    # побажання задаємо тільки стартами BFS, щоб їх можна було зняти.
    clauses = build_clauses(product, index, [], [])
    graph, _ = build_implication_graph(len(index), clauses)
    assignment, _ = solve_2sat(len(index), graph, algorithm)
    if assignment is None:
        return {"catalog_ok": False, "changes": []}

    wishes = {positive(index[p]): ("add", p) for p in wanted}
    wishes.update({negative(index[p]): ("without", p) for p in forbidden})
    candidates = conflict_sources(graph, wishes)
    changes = []
    for lit, (field, part) in wishes.items():
        # зняття іншої умови залишить обидва шляхи до суперечності
        if lit in candidates and not conflict_sources(graph, wishes.keys() - {lit}):
            changes.append({"remove_from": field, "part": part})
    return {"catalog_ok": True, "changes": changes}


def format_suggestions(info):
    """кожна пропозиція є окремим варіантом, який обирає клієнт."""
    if not info["catalog_ok"]:
        return ["Правила моделі суперечливі навіть без побажань. Перевірте каталог."]
    if not info["changes"]:
        return ["Однієї зміни недостатньо. Потрібно зняти щонайменше дві умови."]
    lines = ["Щоб зібрати замовлення, оберіть один із варіантів:"]
    for change in info["changes"]:
        action = "зняти вимогу" if change["remove_from"] == "add" else "зняти заборону"
        lines.append(f'  - {action} на деталь {change["part"]}')
    return lines
