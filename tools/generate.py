"""Генератор великих каталогів для тестів і замірів (Учасник 5).

Приклади запуску з кореня репозиторію:

    python tools/generate.py --components 100000 --deps 2 --conflicts 50000 --seed 1 --out data/generated/big.json
    python tools/generate.py --components 100000 --chain --out data/generated/chain.json
    python tools/generate.py --components 100000 --shape star --out data/generated/star.json

Згенеровані файли не комітимо (data/generated/ у .gitignore): у git лишається
лише генератор і команда, якою файл отримати.
"""
import argparse
import json
import os
import random

PRODUCT_NAME = "P"


def generate_product(n, max_deps, n_conflicts, chain, rng):
    """Опис одного товару: n деталей part_0 ... part_{n-1}.

    chain=True: part_0 -> part_1 -> ... -> part_{n-1} (довгий ланцюжок).
    Інакше кожна деталь має від 0 до max_deps випадкових залежностей.
    Використовуйте random.Random(seed), а не глобальний random: так генератор
    не впливає на інші частини програми й завжди відтворюваний.
    """
    names = [f"part_{i}" for i in range(n)]
    requires = {}
    if chain:
        for i in range(n - 1):
            requires[names[i]] = [names[i + 1]]
    else:
        for i in range(n):
            k = rng.randint(0, max_deps)
            targets = [names[t] for t in rng.sample(range(n), min(k, n)) if t != i]
            if targets:
                requires[names[i]] = targets
    conflicts = []
    if n >= 2:
        for _ in range(n_conflicts):
            a, b = rng.sample(range(n), 2)
            conflicts.append([names[a], names[b]])
    return {"components": names, "requires": requires, "conflicts": conflicts,
            "at_least_one": []}


def generate_shape(shape, n):
    """Форми з відомою за побудовою відповіддю (для великих тестів).

    chain: part_i потребує part_{i+1}; вибір part_0 дає рівно n деталей.
    star:  деталь hub потребує всіх part_i; вибір hub дає n + 1 деталь.
    cycle: part_i потребує part_{(i+1) mod n}; вибір будь-якої дає рівно n деталей.
    """
    names = [f"part_{i}" for i in range(n)]
    if shape == "chain":
        requires = {names[i]: [names[i + 1]] for i in range(n - 1)}
        return {"components": names, "requires": requires, "conflicts": [],
                "at_least_one": []}
    if shape == "star":
        return {"components": ["hub"] + names, "requires": {"hub": list(names)},
                "conflicts": [], "at_least_one": []}
    if shape == "cycle":
        requires = {names[i]: [names[(i + 1) % n]] for i in range(n)}
        return {"components": names, "requires": requires, "conflicts": [],
                "at_least_one": []}
    raise ValueError(f"невідома форма: {shape}")


def build_catalog(product, name=PRODUCT_NAME):
    """Загортає опис товару у формат файлу каталогу."""
    return {"products": {name: product}}


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Генератор великих каталогів")
    parser.add_argument("--components", type=int, default=1000, help="кількість деталей")
    parser.add_argument("--deps", type=int, default=2, help="макс. залежностей на деталь")
    parser.add_argument("--conflicts", type=int, default=0, help="кількість конфліктів")
    parser.add_argument("--chain", action="store_true", help="довгий ланцюжок залежностей")
    parser.add_argument("--shape", choices=["random", "chain", "star", "cycle"],
                        default="random", help="форма каталогу (типово випадкова)")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--out", default="data/generated/catalog.json")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    shape = "chain" if args.chain else args.shape
    if shape == "random":
        product = generate_product(args.components, args.deps, args.conflicts,
                                   False, random.Random(args.seed))
    else:
        product = generate_shape(shape, args.components)
        if args.conflicts and args.components >= 2:
            rng = random.Random(args.seed)
            names = product["components"]
            for _ in range(args.conflicts):
                a, b = rng.sample(range(len(names)), 2)
                product["conflicts"].append([names[a], names[b]])
    folder = os.path.dirname(args.out)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as file:
        json.dump(build_catalog(product), file, ensure_ascii=False)
    print(f"Записано {args.out}: деталей {len(product['components'])}, "
          f"залежностей {sum(len(v) for v in product['requires'].values())}, "
          f"конфліктів {len(product['conflicts'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
