""" Читання та перевірка каталогу і замовлення."""

import json


def read_json(path):
    """Читає файл у UTF-8. У разі помилки JSON показує її місце."""
    try:
        with open(path, encoding="utf-8-sig") as file:
            return json.load(file)
    except json.JSONDecodeError as error:
        raise ValueError(
            f"помилка JSON у {path}, рядок {error.lineno}, "
            f"стовпчик {error.colno}: {error.msg}"
        ) from error
    except UnicodeDecodeError as error:
        raise ValueError(f"збережіть файл {path} у кодуванні UTF-8") from error


def load_catalog(path):
    """Читає каталог і додає пропущені необов'язкові поля."""
    try:
        catalog = read_json(path)
    except FileNotFoundError as error:
        raise ValueError(f"файл {path} не знайдено") from error
    except OSError as error:
        raise ValueError(f"не вдалося прочитати {path}: {error.strerror}") from error

    # Неправильну структуру пояснить validate_catalog.
    if isinstance(catalog, dict) and isinstance(catalog.get("products"), dict):
        for product in catalog["products"].values():
            if isinstance(product, dict):
                product.setdefault("requires", {})
                product.setdefault("conflicts", [])
                product.setdefault("at_least_one", [])
    return catalog


def load_order(path):
    """Повертає назву товару, список бажаних і список заборонених деталей."""
    order = read_json(path)
    if not isinstance(order, dict):
        raise ValueError("замовлення має бути об'єктом JSON")
    return order["product"], order.get("add", []), order.get("without", [])


def check_pairs(name, field, pairs, known):
    """Перевіряє, що кожна пара містить рівно дві відомі деталі."""
    if not isinstance(pairs, list):
        return [f'{name}: "{field}" має бути списком пар']

    errors = []
    for pair in pairs:
        if not isinstance(pair, list) or len(pair) != 2:
            errors.append(f'{name}: у "{field}" очікується пара [a, b], а не {pair!r}')
            continue
        for part in pair:
            if not isinstance(part, str) or part not in known:
                errors.append(f'{name}: у "{field}" невідома деталь "{part}"')
    return errors


def check_requires(name, requires, known):
    """Перевіряє назви деталей з обох боків кожної залежності."""
    if not isinstance(requires, dict):
        return [f"{name}: поле \"requires\" має бути об'єктом"]

    errors = []
    for part, dependencies in requires.items():
        if part not in known:
            errors.append(f'{name}: у "requires" невідома деталь "{part}"')
        if not isinstance(dependencies, list):
            errors.append(f'{name}: залежності "{part}" мають бути списком')
            continue
        for dependency in dependencies:
            if not isinstance(dependency, str) or dependency not in known:
                errors.append(f'{name}: "{part}" потребує невідому деталь "{dependency}"')
    return errors


def validate_product(name, product):
    """Збирає помилки в описі однієї моделі кавоварки."""
    if not isinstance(product, dict):
        return [f"{name}: опис товару має бути об'єктом"]
    parts = product.get("components")
    if not isinstance(parts, list):
        return [f'{name}: "components" має бути списком']

    errors = []
    known = set()
    for part in parts:
        if not isinstance(part, str) or not part.strip():
            errors.append(f"{name}: назва деталі має бути непорожнім рядком, а не {part!r}")
        elif part in known:
            errors.append(f'{name}: деталь "{part}" повторюється')
        else:
            known.add(part)

    errors += check_requires(name, product.get("requires", {}), known)
    for field in ["conflicts", "at_least_one"]:
        errors += check_pairs(name, field, product.get(field, []), known)
    return errors


def validate_catalog(catalog):
    """Повертає список помилок усіх товарів. Порожній список означає успіх."""
    if not isinstance(catalog, dict) or not isinstance(catalog.get("products"), dict):
        return ['у каталозі немає розділу "products" з описами товарів']

    errors = []
    for name, product in catalog["products"].items():
        if not isinstance(name, str) or not name.strip():
            errors.append("назва товару має бути непорожнім рядком")
        errors += validate_product(name, product)
    return errors


def validate_order(catalog, product, wanted, forbidden):
    """Перевіряє формат і назви. Суперечності перевірить алгоритм 2-SAT."""
    products = catalog["products"]
    if not isinstance(product, str) or not product.strip():
        return ['поле "product" має бути непорожнім рядком']
    if product not in products:
        available = ", ".join(products) or "немає товарів"
        return [f'товар "{product}" не знайдено. Доступні: {available}']

    known = set(products[product]["components"])
    errors = []
    for field, parts in [("add", wanted), ("without", forbidden)]:
        if not isinstance(parts, list):
            errors.append(f'поле "{field}" має бути списком')
            continue
        for part in parts:
            if not isinstance(part, str) or part not in known:
                errors.append(f'деталь "{part}" недоступна для товару "{product}"')
    return errors
