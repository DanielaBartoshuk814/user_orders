"""Графічний інтерфейс Tkinter для перевірки замовлення."""
import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText

from assembly import assemble_order

def model_graph(product):
    """Розкладаємо кожну групу зв'язаних деталей по рядах обходом у ширину."""
    names = product["components"]
    edges = []
    for part, dependencies in product.get("requires", {}).items():
        for other in dependencies:
            if part != other:
                edges.append(("requires", part, other))
    for rule in ("conflicts", "at_least_one"):
        for a, b in product.get(rule, []):
            edges.append((rule, a, b))

    edges = list(dict.fromkeys(edges))
    # Напрямок стрілок потрібен при малюванні, а для розміщення йдемо в обидва боки.
    neighbors = {name: [] for name in names}
    for rule, a, b in edges:
        neighbors[a].append(b)
        neighbors[b].append(a)

    # Починаємо з деталей, які самі щось потребують. Потім обходимо цикли та решту.
    targets = {b for kind, a, b in edges if kind == "requires"}
    starts = [a for kind, a, b in edges if kind == "requires" and a not in targets]
    groups = []
    seen = set()
    for start in starts + names:
        if start in seen:
            continue
        group = []
        row = [start]
        seen.add(start)
        while row:
            group.append(row)
            next_row = []
            for name in row:
                for other in neighbors[name]:
                    if other not in seen:
                        seen.add(other)
                        next_row.append(other)
            row = next_row
        groups.append(group)

    # Менші групи розміщуємо поруч, якщо в останніх рядах є вільне місце.
    rows = []
    for group in sorted(groups, key=len, reverse=True):
        width = max(map(len, group))
        first = len(rows)
        while first > 0 and len(rows[first-1]) + width <= 3:
            first -= 1
        for i, row in enumerate(group, first):
            if i == len(rows):
                rows.append([])
            rows[i].extend(row)
    return rows, edges


def conflict_info(product, paths, wanted, forbidden):
    """Зі шляхів між літералом і його запереченням дістаємо деталі та правила."""
    names = product["components"]
    parts = set()
    rules = set()
    reasons = []
    bans = []
    for path in paths:
        for u, v in zip(path, path[1:]):
            a, b = names[u // 2], names[v // 2]
            parts.update((a, b))
            if u % 2 == v % 2:
                # Для НЕ B -> НЕ A виділяємо ту саму стрілку A -> B.
                if u % 2 == 1:
                    a, b = b, a
                rules.add(("requires", a, b))
                continue

            if a == b:
                if a in wanted and a in forbidden:
                    reasons.append(f'Одночасно "Хочу" і "Не хочу" для деталі "{a}".')
                elif u % 2 == 0 and a in forbidden:
                    bans.append(a)
                elif u % 2 == 0:
                    rules.add(("conflicts", a, a))
                    reasons.append(f'Правило моделі забороняє деталь "{a}".')
                elif a not in wanted:
                    rules.add(("at_least_one", a, a))
                    reasons.append(f'За правилами моделі деталь "{a}" обов’язкова.')
                continue

            # Несумісність дає A -> НЕ B, а вимога хоча б однієї деталі - НЕ A -> B.
            rule = "conflicts" if u % 2 == 0 else "at_least_one"
            if (rule, b, a) in rules:
                continue
            rules.add((rule, a, b))
            rules.add((rule, b, a))
            if rule == "conflicts":
                reasons.append(f'Несумісні деталі "{a}" і "{b}".')
            else:
                reasons.append(f'Потрібна хоча б одна з деталей "{a}" і "{b}".')
    for part in bans:
        reasons.append(f'Ви заборонили деталь "{part}", яка потрібна за інших вибраних умов.')
    return parts, rules, list(dict.fromkeys(reasons))


def run_gui(catalog, algorithm="tarjan"):
    """Збирає вибір у вікні та передає його до assemble_order."""

    products = catalog["products"]
    if not products:
        raise ValueError("у каталозі немає моделей для графічного інтерфейсу")

    try:
        window = tk.Tk()
    except tk.TclError as error:
        raise ValueError("Не вдалося відкрити вікно Tkinter. Скористайтеся режимом --product.") from error
    window.title("Збірка замовлення")
    window.minsize(930, 600)
    window.geometry(f"{min(1130, window.winfo_screenwidth()-40)}x{min(790, window.winfo_screenheight()-70)}")
    product_var = tk.StringVar(value=next(iter(products)))

    frame = ttk.Frame(window, padding=10)
    frame.pack(fill="both", expand=True)
    frame.columnconfigure(1, weight=1)
    frame.rowconfigure(1, weight=1)
    ttk.Label(frame, text="Модель:").grid(row=0, column=0, sticky="w")
    product_box = ttk.Combobox(frame, textvariable=product_var,
                               values=list(products), state="readonly", width=24)
    product_box.grid(row=0, column=0, padx=6)
    ttk.Label(frame, text='На схемі ліва кнопка миші перемикає "Хочу", права - "Не хочу".').grid(
        row=0, column=1, sticky="w", padx=10)

    parts_frame = ttk.LabelFrame(frame, text="Деталі та побажання")
    parts_frame.grid(row=1, column=0, sticky="nsew", pady=8)
    canvas = tk.Canvas(parts_frame, width=385, height=420, highlightthickness=0)
    scrollbar = ttk.Scrollbar(parts_frame, orient="vertical", command=canvas.yview)
    parts_list = ttk.Frame(canvas)
    parts_list.bind("<Configure>", lambda event: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0, 0), window=parts_list, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    rows, edges = [], []
    bad_parts, bad_rules, added = set(), set(), set()
    wanted_vars = {}
    forbidden_vars = {}
    labels = {}
    graph_frame = ttk.LabelFrame(frame, text="Загальна схема моделі")
    graph_frame.grid(row=1, column=1, sticky="nsew", padx=(8, 0), pady=8)
    graph_frame.columnconfigure(0, weight=1)
    graph_frame.rowconfigure(0, weight=1)
    graph = tk.Canvas(graph_frame, width=670, height=435, bg="white")
    scroll = ttk.Scrollbar(graph_frame, command=graph.yview)
    horizontal = ttk.Scrollbar(graph_frame, orient="horizontal", command=graph.xview)
    graph.configure(yscrollcommand=scroll.set, xscrollcommand=horizontal.set)
    graph.grid(row=0, column=0, sticky="nsew")
    scroll.grid(row=0, column=1, sticky="ns")
    horizontal.grid(row=1, column=0, sticky="ew")
    ttk.Label(graph_frame, text="Стрілка - потребує. Пунктир - несумісні. Крапки - хоча б одна.").grid(
        row=2, column=0, sticky="w", padx=5)
    ttk.Label(graph_frame, text="Зелене - хочу, синє - додано, жовте - не хочу. Червоне - причина конфлікту.").grid(
        row=3, column=0, sticky="w", padx=5)

    status = ttk.Label(frame, wraplength=885)
    status.grid(row=2, column=0, columnspan=2, sticky="w", pady=3)
    fixes = ttk.Frame(frame)
    fixes.grid(row=3, column=0, columnspan=2, sticky="w")
    result_box = ScrolledText(frame, height=6, wrap="word", state="disabled",
                              font="TkDefaultFont", padx=8, pady=5)
    result_box.grid(row=4, column=0, columnspan=2, sticky="nsew", pady=6)
    buttons = []
    items = {}

    def draw_graph():
        graph.delete("all")
        items.clear()
        width = max(graph.winfo_width() - 4, max(map(len, rows), default=1) * 207)
        height = graph.winfo_height() - 4
        spacing = max(60, min(105, height // max(1, len(rows))))
        graph.configure(scrollregion=(0, 0, width, len(rows) * spacing))
        dash = {"requires": (), "conflicts": (6, 3), "at_least_one": (2, 3)}
        positions = {}
        for i, row in enumerate(rows):
            for j, name in enumerate(row):
                x = width * (2 * j + 1) // (2 * len(row))
                positions[name] = (x, spacing // 2 + spacing * i)

        # Якщо між двома деталями кілька правил, розносимо лінії.
        offsets = {}
        for rule, a, b in edges:
            x, y = positions[a]
            u, v = positions[b]
            pair = frozenset((a, b))
            shift = offsets.get(pair, 0)
            offsets[pair] = shift + 9
            if y != v:
                x += shift
                u += shift
                dy = 21 if y < v else -21
                middle = (y + v) // 2
                points = (x, y + dy, x, middle, u, middle, u, v - dy)
            elif a == b:
                x += 3 * shift
                points = (x - 12, y - 21, x, y - 37, x + 12, y - 21)
            elif abs(x - u) > 350:
                points = (x, y - 21, x, y - 29, u, y - 29, u, y - 21)
            else:
                dx = 92 if x < u else -92
                points = (x + dx, y + shift, u - dx, v + shift)
            marked = (rule, a, b) in bad_rules
            color = "firebrick" if marked else "#666666"
            graph.create_line(*points, fill=color, width=3 if marked else 2, smooth=True,
                              dash=dash[rule], arrow="last" if rule == "requires" else "none")

        for name, (x, y) in positions.items():
            fill = "white"
            if wanted_vars[name].get():
                fill = "#d9f3d9"
            elif forbidden_vars[name].get():
                fill = "#fff0ba"
            elif name in added:
                fill = "#dcecff"
            bad = name in bad_parts
            border = "firebrick" if bad else "#666666"
            box = graph.create_rectangle(x-92, y-21, x+92, y+21, fill=fill, outline=border,
                                         width=3 if bad else 1, tags="part")
            text = graph.create_text(x, y, text=name, width=180, justify="center",
                                     font=("TkDefaultFont", 10), tags="part")
            items[box] = items[text] = name

    def toggle(event):
        item = graph.find_withtag("current")[0]
        name = items[item]
        var = wanted_vars[name] if event.num == 1 else forbidden_vars[name]
        var.set(not var.get())
        check_order()

    graph.tag_bind("part", "<Button-1>", toggle)
    graph.tag_bind("part", "<Button-3>", toggle)
    graph.bind("<Configure>", lambda event: draw_graph())

    def apply_fix(change):
        name = change["part"]
        if change["remove_from"] == "add":
            wanted_vars[name].set(False)
        else:
            forbidden_vars[name].set(False)
        check_order()

    def check_order():
        nonlocal bad_parts, bad_rules, added
        wanted = [name for name, var in wanted_vars.items() if var.get()]
        forbidden = [name for name, var in forbidden_vars.items() if var.get()]
        result = assemble_order(catalog, product_var.get(), wanted, forbidden, algorithm,
                                suggest=True, with_paths=True)
        added = {name for name, reason in result["added"]}
        bad_parts, bad_rules = set(), set()
        for button in buttons:
            button.destroy()
        buttons.clear()
        fixes.grid_remove()
        if result["ok"]:
            total = len(wanted) + len(added)
            status.configure(text=f"Можна зібрати. Замовлено: {len(wanted)}, додано: {len(added)}, усього: {total}.",
                             foreground="darkgreen")
        else:
            product = products[product_var.get()]
            bad_parts, bad_rules, reasons = conflict_info(product, result["paths"], wanted, forbidden)
            reason = reasons[0] if reasons else "Конфлікт умов."
            info = result["suggestions"]
            if not info["catalog_ok"]:
                reason = "Правила моделі суперечливі навіть без побажань."
            elif not info["changes"]:
                reason += " Однієї зміни недостатньо."
            elif len(reasons) > 1:
                reason += " Решта причин наведені нижче."
            status.configure(text=reason, foreground="firebrick")
            if info["changes"]:
                fixes.grid()
            for i, change in enumerate(info["changes"], 1):
                action = "Зняти вимогу" if change["remove_from"] == "add" else "Зняти заборону"
                button = ttk.Button(fixes, text=f"F{i}: {action} - {change['part']}",
                                    command=lambda c=change: apply_fix(c))
                button.pack(side="left", padx=(0, 8), pady=3)
                buttons.append(button)

        for name, label in labels.items():
            label.configure(foreground="firebrick" if name in bad_parts else "")
        draw_graph()
        result_box.configure(state="normal")
        result_box.delete("1.0", "end")
        if result["ok"]:
            # У підсумку вже є кількість замовлених і доданих деталей.
            for part in wanted:
                result_box.insert("end", f"Замовлено: {part}\n")
            for part, reason in result["added"]:
                result_box.insert("end", f"Додано: {part} - {reason}\n")
            for part in forbidden:
                result_box.insert("end", f"Не встановлювати: {part}\n")
        else:
            # Спочатку показуємо звичайні назви, далі обидва шляхи 2-SAT.
            for row in rows:
                for a in row:
                    for b in product.get("requires", {}).get(a, []):
                        if ("requires", a, b) in bad_rules:
                            result_box.insert("end", f"{a} потребує {b}.\n")
            for reason in reasons:
                result_box.insert("end", reason + "\n")
            result_box.insert("end", "\n" + "\n".join(result["explanation"]))
        result_box.configure(state="disabled")

    def show_components(event=None):
        nonlocal rows, edges
        canvas.yview_moveto(0)
        graph.yview_moveto(0)
        graph.xview_moveto(0)
        for child in parts_list.winfo_children():
            child.destroy()
        wanted_vars.clear()
        forbidden_vars.clear()
        labels.clear()
        product = products[product_var.get()]
        rows, edges = model_graph(product)
        for col, title in enumerate(("Деталь", "Хочу", "Не хочу")):
            ttk.Label(parts_list, text=title).grid(row=0, column=col, padx=8)
        for row, name in enumerate(product["components"], 1):
            wanted_vars[name] = tk.BooleanVar()
            forbidden_vars[name] = tk.BooleanVar()
            labels[name] = ttk.Label(parts_list, text=name)
            labels[name].grid(row=row, column=0, sticky="w", padx=8, pady=2)
            ttk.Checkbutton(parts_list, variable=wanted_vars[name], command=check_order).grid(row=row, column=1)
            ttk.Checkbutton(parts_list, variable=forbidden_vars[name], command=check_order).grid(row=row, column=2)
        check_order()

    product_box.bind("<<ComboboxSelected>>", show_components)
    ttk.Button(frame, text="Очистити", command=show_components).grid(row=0, column=0, sticky="e")
    window.bind("<F1>", lambda event: buttons[0].invoke() if buttons else None)
    window.bind("<F2>", lambda event: buttons[1].invoke() if len(buttons) > 1 else None)
    show_components()
    window.mainloop()
