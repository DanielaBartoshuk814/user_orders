"""Заміри часу повного шляху assemble_order (Учасник 5).

Запуск з кореня репозиторію (будь-яким із способів):

    python tools/benchmark.py
    python -m tools.benchmark --sizes 1000 10000 100000 --repeat 3 --plot docs/benchmark.png
    pypy3 tools/benchmark.py            # бонус: додати стовпчик PyPy у таблицю звіту

Генерація даних відбувається ДО запуску таймера. Кожен замір повторюється
кілька разів, береться найменший час.
"""
import argparse
import os
import random
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from assembly import assemble_order  # noqa: E402
from tools.generate import generate_product  # noqa: E402


def measure(n, algorithm, chain=False, repeat=3):
    """Повертає (найкращий час у секундах, чи можна зібрати замовлення)."""
    rng = random.Random(n)
    product = generate_product(n, 2, n // 10, chain, rng)
    catalog = {"products": {"P": product}}
    wanted = [product["components"][0]]
    best = None
    result = None
    for _ in range(repeat):
        start = time.perf_counter()
        result = assemble_order(catalog, "P", wanted, [], algorithm)
        elapsed = time.perf_counter() - start
        if best is None or elapsed < best:
            best = elapsed
    return best, result["ok"]


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Бенчмарки assemble_order")
    parser.add_argument("--sizes", type=int, nargs="+",
                        default=[1_000, 3_000, 10_000, 30_000, 100_000])
    parser.add_argument("--algorithms", nargs="+", default=["kosaraju", "tarjan"],
                        choices=["kosaraju", "tarjan"])
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--plot", help="зберегти графік (log-log) у цей файл, напр. docs/benchmark.png")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    series = {}
    print("| n | алгоритм | випадкові залежності, с | ланцюг, с |")
    print("|---|---|---|---|")
    for algorithm in args.algorithms:
        series[algorithm] = []
        for n in args.sizes:
            t_random, _ = measure(n, algorithm, False, args.repeat)
            t_chain, _ = measure(n, algorithm, True, args.repeat)
            series[algorithm].append(t_random)
            print(f"| {n:,} | {algorithm} | {t_random:.3f} | {t_chain:.3f} |".replace(",", " "))
    if args.plot:
        import matplotlib.pyplot as plt  # matplotlib не реалізує 2-SAT: можна
        for algorithm, times in series.items():
            plt.loglog(args.sizes, times, marker="o", label=algorithm)
        plt.xlabel("кількість деталей n")
        plt.ylabel("час, с")
        plt.grid(True, which="both", alpha=0.3)
        plt.legend()
        folder = os.path.dirname(args.plot)
        if folder:
            os.makedirs(folder, exist_ok=True)
        plt.savefig(args.plot, dpi=150, bbox_inches="tight")
        print(f"Графік збережено: {args.plot}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
