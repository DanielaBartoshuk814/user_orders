from encoding import literal_name

def build_implication_graph(n_vars, clauses) -> tuple[list[list[int]], dict]:
    """
    безпосередньо будує кососиметричний граф імплікацій 
    інтерпретуючи кожен диз'юнкт як імплікацію не_а -> b та її контрапозицію 
    у вигляді ребер, в результаті ми формуємо список з списків суміжності
    з 2*n_vars вершинами починаючи з 0 та до кожного ребра повертає пояснення
    з якого правила воно випливає, ребра не дублюються
    """
    graph = [[] for _ in range(2 * n_vars)]
    edge_reason = {}
    for a, b, reason in clauses:
        for u, v in ((a ^ 1, b), (b ^ 1, a)):
            if (u, v) not in edge_reason:
                graph[u].append(v)
                edge_reason[(u, v)] = reason
    return graph, edge_reason

def transpose(graph):
    """
    формує транспонований граф, фактично міняє
    всі 'стрілки' у нашому графі імплікацій обертаючи їх в протилежну
    сторону
    """
    reversed_graph = [[] for _ in graph]
    for u in range(len(graph)):
        for v in graph[u]:
            reversed_graph[v].append(u)
    return reversed_graph

def graph_to_dot(graph, names):
    """
    корисна функція для подання графу у .dot форматі,
    що дозволяє візуалізувати його перетворивши у зображення
    завдяки graphviz
    """
    def quoted(literal):
        name = literal_name(literal, names).replace('"', '\\"')
        return f'"{name}"'

    lines = ["digraph implications {"]
    for u in range(len(graph)):
        for v in graph[u]:
            lines.append(f"    {quoted(u)} -> {quoted(v)};")
    lines.append("}")
    return "\n".join(lines)
