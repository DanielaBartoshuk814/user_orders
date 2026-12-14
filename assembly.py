"""Збирає результат роботи модулів алгоритму для одного замовлення."""

from collections import deque

from encoding import build_clauses, make_index, negative, positive, literal_name
from graph import build_implication_graph
from suggestions import format_suggestions, suggest_changes
from two_sat import conflicting_variables, solve_2sat


def propagate(graph, start, value, cause):
    """Поширює правду від літерала; у разі суперечності відкочує цей крок."""
    if value[start] is not None:
        return value[start]

    changed = []
    queue = [start]
    value[start] = True
    value[start ^ 1] = False
    changed.extend((start, start ^ 1))
    cursor = 0

    while cursor < len(queue):
        source = queue[cursor]
        cursor += 1
        for target in graph[source]:
            if value[target] is False:
                for literal in changed:
                    value[literal] = None
                    cause[literal] = None
                return False
            if value[target] is None:
                value[target] = True
                value[target ^ 1] = False
                cause[target] = (source, target)
                changed.extend((target, target ^ 1))
                queue.append(target)
    return True


def minimal_assignment(n_vars, graph, forced):
    """Шукає мінімальне за включенням розв'язання, надаючи перевагу False."""
    value = [None] * (2 * n_vars)
    cause = [None] * (2 * n_vars)

    for literal in forced:
        if not propagate(graph, literal, value, cause):
            raise ValueError("примусові літерали суперечать один одному")

    for variable in range(n_vars):
        if value[positive(variable)] is None:
            if not propagate(graph, negative(variable), value, cause):
                propagate(graph, positive(variable), value, cause)

    assignment = [value[positive(variable)] is True for variable in range(n_vars)]
    causes = [cause[positive(variable)] for variable in range(n_vars)]
    return assignment, causes


def bfs_path(graph, start, goal):
    """Повертає найкоротший шлях між двома літералами або None."""
    parent = {start: None}
    queue = deque([start])
    while queue:
        source = queue.popleft()
        if source == goal:
            break
        for target in graph[source]:
            if target not in parent:
                parent[target] = source
                queue.append(target)
    if goal not in parent:
        return None

    path = []
    vertex = goal
    while vertex is not None:
        path.append(vertex)
        vertex = parent[vertex]
    return list(reversed(path))


def explain_conflict(var, graph, edge_reason, names, paths=None):
    """Показує два ланцюжки правил між деталлю та її запереченням."""
    positive_literal = positive(var)
    negative_literal = negative(var)
    lines = []

    for start, goal, heading in (
        (positive_literal, negative_literal, f"Якщо встановити {names[var]}:"),
        (negative_literal, positive_literal, f"Якщо не встановлювати {names[var]}:"),
    ):
        lines.append(heading)
        path = bfs_path(graph, start, goal)
        if path:
            if paths is not None:
                paths.append(path)
            for source, target in zip(path, path[1:]):
                reason = edge_reason.get((source, target), "виконується правило каталогу")
                lines.append(
                    f"  {literal_name(source, names)} → {literal_name(target, names)} ({reason})"
                )

    lines.append("Обидва варіанти суперечливі, тому замовлення зібрати неможливо.")
    return lines


def assemble_order(catalog, product_name, wanted, forbidden, algorithm="tarjan", *,
                   suggest=False, with_paths=False):
    """Поєднує каталог, 2-SAT та пояснення у спільний словник результату."""
    product = catalog["products"][product_name]
    names = product["components"]
    index = make_index(names)
    requested = list(dict.fromkeys(wanted))
    excluded = list(dict.fromkeys(forbidden))

    clauses = build_clauses(product, index, requested, excluded)
    graph, edge_reason = build_implication_graph(len(names), clauses)
    assignment, component = solve_2sat(len(names), graph, algorithm)

    result = {"ok": assignment is not None, "product": product_name,
              "requested": requested, "added": [], "explanation": []}
    if assignment is None:
        bad_variables = conflicting_variables(len(names), component)
        bad_set = set(bad_variables)
        bad = next((index[p] for p in requested if index[p] in bad_set), bad_variables[0])
        if suggest:
            result["suggestions"] = suggest_changes(product, index, requested, excluded, algorithm)
        if not with_paths:
            result["explanation"] = explain_conflict(bad, graph, edge_reason, names)
            return result

        # якщо один шлях не охоплює всі конфлікти, шукаємо наступний
        # для деталі, яку ще не виділили. Це потрібно лише у вікні.
        result["paths"] = []
        shown = set()
        for var in [bad] + bad_variables:
            if var in shown:
                continue
            paths = []
            lines = explain_conflict(var, graph, edge_reason, names, paths)
            result["paths"].extend(paths)
            result["explanation"].extend(lines)
            for path in paths:
                shown.update(literal // 2 for literal in path)
        return result

    forced = [positive(index[part]) for part in requested]
    forced.extend(negative(index[part]) for part in excluded)
    minimal, causes = minimal_assignment(len(names), graph, forced)
    requested_set = set(requested)

    for part_index, installed in enumerate(minimal):
        if not installed or names[part_index] in requested_set:
            continue
        edge = causes[part_index]
        reason = edge_reason.get(edge, "потрібна для виконання правил замовлення")
        result["added"].append((names[part_index], reason))
    return result


def format_result(result):
    """Форматує спільний результат для командного рядка та графічного вікна."""
    lines = [f"Товар: {result['product']}"]
    if not result["ok"]:
        lines.append("Замовлення НЕМОЖЛИВО зібрати.")
        if "suggestions" in result:
            lines.extend(format_suggestions(result["suggestions"]))
            lines.append("")
        lines.extend(result["explanation"])
        return "\n".join(lines)

    lines.append("Замовлення МОЖНА зібрати.")
    lines.append(f"Замовлено клієнтом ({len(result['requested'])}):")
    lines.extend(f"  + {part}" for part in result["requested"])
    lines.append(f"Додано через залежності ({len(result['added'])}):")
    lines.extend(f"  + {part} - {reason}" for part, reason in result["added"])
    total = len(result["requested"]) + len(result["added"])
    lines.append(f"Усього деталей до встановлення: {total}")
    return "\n".join(lines)
