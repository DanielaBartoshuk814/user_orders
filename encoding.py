def make_index(components):
    """
    індексує кожну деталь у вигляді словника деталь - індекс, для того щоб 
    в подальшому зробити зручним звертання та побудову графу
    опираючись на вершини за їхнім номером, а не positive/negative(name)
    що було б громіздким та непрактичним у операціях над клозами
    викликаємо раз лише на вході щоб проіндексувати всі деталі
    """
    return {name: i for i, name in enumerate(components)}

# """
# наступними йдуть серії функцій для опрацювання
# та роботи з літералами, де всього виділяється 2n
# слотів, де n - к-сть деталей, тому що під кожну деталь
# зарезервовано 2 місця - x-іте та x-(і+1), для True/False
# значення літералу відповідно. отож реалізовані такі функції
# для призначення деталі істинного/запереченого значення, та функція заперечення
# літералу (negate) котра використовує xor операцію міняючи останній біт числа на протилежний,
# зарахунок чого
# й працює заперечення. та реалізовані обернені функції - повернення id (індексу) деталі за
# літералом, та назви деталі з її індексу
# """
def positive(i):
    return 2*i
def negative(i):
    return 2*i + 1

def negate(literal):
    return literal ^ 1
def var_of(literal):
    return literal // 2
def literal_name(literal, names):
    name = names[var_of(literal)]
    return name if literal % 2 == 0 else f"НЕ {name}"

def build_clauses(product, index, wanted, forbidden) -> list[tuple[int, int, str]]:
    """
    створення окремих диз'юнктів беручи правила product (залежності для кожної
    деталі, її несумісності, та правила по типу 'принаймні одне з двох має бути'
    крім цього додавання клоз деталь-деталь чи її версія з оберненим літералом для
    побажань користувача щодо вилучення/додавання деталей

    повертає готовий масив clauses котрий складається з усіх таких диз'юнктів
    формату a, b та причина чому цей диз'юнкт доданий
    """
    clauses = []
    for comp, dependencies in product.get("requires", {}).items():
        for dep in dependencies:
            if dep != comp:
                clauses.append((negative(index[comp]), positive(index[dep]),
                 f"{comp} потребує {dep}"))
    for a, b in product.get("conflicts", []):
        clauses.append((negative(index[a]), negative(index[b]), f"несумісні: {a} і {b}"))
    for a, b in product.get("at_least_one", []):
        clauses.append((positive(index[a]), positive(index[b]), f"потрібна принаймні одна з: {a}, {b}"))
    for comp in wanted:
        literal = positive(index[comp])
        clauses.append((literal, literal, f"клієнт замовив {comp}"))
    for comp in forbidden:
        literal = negative(index[comp])
        clauses.append((literal, literal, f"клієнт відмовився від {comp}"))
    return clauses
