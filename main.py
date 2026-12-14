"""Запуск програми з командного рядка."""

import argparse
import json
import sys
from pathlib import Path

from assembly import assemble_order, format_result
from data_io import load_catalog, load_order, validate_catalog, validate_order
from encoding import build_clauses, make_index
from graph import build_implication_graph, graph_to_dot


def parse_args(argv=None):
    """Читає аргументи з термінала або зі списку, переданого в тесті."""
    parser = argparse.ArgumentParser(
        prog="main.py",
        description="Перевіряє, чи можна зібрати замовлення кавоварки за правилами 2-SAT.",
        allow_abbrev=False,
    )
    parser.add_argument("--data", required=True, metavar="PATH", help="каталог товарів в форматі JSON")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--product", metavar="NAME", help="назва моделі")
    source.add_argument("--order", metavar="PATH", help="замовлення у файлі JSON")
    parser.add_argument("--add", nargs="*", metavar="C", help="бажані деталі")
    parser.add_argument("--without", nargs="*", metavar="C", help="заборонені деталі")
    parser.add_argument(
        "--algorithm",
        choices=["tarjan", "kosaraju"],
        default="tarjan",
        help="алгоритм пошуку компонент зв'язності (типово tarjan)",
    )
    parser.add_argument("--suggest", action="store_true",
                        help="у разі відмови знайти всі варіанти зняття однієї умови")
    parser.add_argument("--list", action="store_true", help="показати моделі та деталі")
    parser.add_argument("--json", action="store_true", help="вивести результат у JSON")
    parser.add_argument(
        "--gui", action="store_true", help="відкрити графічний інтерфейс"
    )
    parser.add_argument(
        "--dot", metavar="PATH",
        help="зберегти граф імплікацій замовлення у форматі Graphviz (.dot)",
    )

    args = parser.parse_args(argv)
    if args.order is not None and (args.add is not None or args.without is not None):
        parser.error("для --order вкажіть add і without у самому файлі")
    args.add = args.add or []
    args.without = args.without or []
    return args


def print_catalog(catalog):
    """Друкує кожну модель та її додаткові деталі окремим рядком."""
    for name, product in catalog["products"].items():
        print(name + ": " + ", ".join(product["components"]))


def get_order(args):
    """Бере замовлення з файлу або з аргументів командного рядка."""
    if args.order is not None:
        try:
            return load_order(args.order)
        except KeyError as error:
            raise ValueError('у замовленні немає поля "product"') from error
        except FileNotFoundError as error:
            raise ValueError(f"файл {args.order} не знайдено") from error
        except (OSError, ValueError) as error:
            raise ValueError(f"помилка у файлі замовлення: {error}") from error
    if args.product is None:
        raise ValueError(
            "вкажіть --product або --order, для перегляду моделей — --list"
        )
    return args.product, args.add, args.without


def export_dot(catalog, product, wanted, forbidden, path):
    """Будує граф імплікацій замовлення і зберігає його у файл .dot."""
    description = catalog["products"][product]
    names = description["components"]
    clauses = build_clauses(description, make_index(names),
                            list(dict.fromkeys(wanted)), list(dict.fromkeys(forbidden)))
    graph, _ = build_implication_graph(len(names), clauses)
    with open(path, "w", encoding="utf-8") as file:
        file.write(graph_to_dot(graph, names) + "\n")


def print_errors(errors):
    """Друкує всі знайдені помилки у стандартний потік помилок."""
    for message in errors:
        print(f"Помилка: {message}", file=sys.stderr)


def main(argv=None):
    """Повертає 0 для успіху, 1 для суперечності або 2 для помилки вводу."""
    args = parse_args(argv)
    try:
        catalog = load_catalog(args.data)
        errors = validate_catalog(catalog)
        if errors:
            print_errors(errors)
            return 2

        if args.list:
            if args.json:
                print(json.dumps(catalog, ensure_ascii=False, indent=2))
            else:
                print_catalog(catalog)
            return 0

        if args.gui:
            if not catalog["products"]:
                raise ValueError("у каталозі немає моделей для графічного інтерфейсу")
            try:
                from gui import run_gui

                run_gui(catalog, args.algorithm)
            except ImportError as error:
                raise ValueError(
                    "для графічного інтерфейсу потрібен Tkinter"
                ) from error
            return 0

        product, wanted, forbidden = get_order(args)
    except ValueError as error:
        print_errors([str(error)])
        return 2

    errors = validate_order(catalog, product, wanted, forbidden)
    if errors:
        print_errors(errors)
        return 2

    if args.dot is not None:
        try:
            output = Path(args.dot)
            if output.exists() and any(output.samefile(src) for src in (args.data, args.order) if src):
                print_errors(["для --dot вкажіть окремий файл, щоб не перезаписати вхідні дані"])
                return 2
            export_dot(catalog, product, wanted, forbidden, args.dot)
        except OSError as error:
            print_errors([f"не вдалося записати {args.dot}"])
            return 2

    result = assemble_order(catalog, product, wanted, forbidden, args.algorithm, suggest=args.suggest)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(format_result(result))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
