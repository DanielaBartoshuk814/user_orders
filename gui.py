"""Графічний інтерфейс Tkinter для перевірки замовлення."""

from encoding import make_index, negate, negative, positive


def model_graph(product):
    """Розкладаємо кожну групу зв'язаних деталей по рядах обходом у ширину."""
    names = product["components"]
    requires = product.get("requires", {})
    targets = set()
    edges = []
    for part, dependencies in requires.items():
        targets.update(dependencies)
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
    starts = [name for name in requires if requires[name] and name not in targets]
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
        while first > 0 and len(rows[first - 1]) + width <= 3:
            first -= 1
        for i, row in enumerate(group, first):
            if i == len(rows):
                rows.append([])
            rows[i].extend(row)
    return rows, edges


def conflict_info(product, paths, wanted, forbidden):
    """Знаходимо, які саме деталі та зв'язки виділити червоним."""
    names = product["components"]
    index = make_index(names)
    parts = set()
    steps = set()
    for path in paths:
        for vertex in path:
            parts.add(names[vertex // 2])
        for u, v in zip(path, path[1:]):
            # A -> B і НЕ B -> НЕ A відповідають одному правилу.
            steps.add((u, v))
            steps.add((negate(v), negate(u)))

    rules = set()
    reasons = []
    for a, dependencies in product.get("requires", {}).items():
        for b in dependencies:
            if (positive(index[a]), positive(index[b])) in steps:
                rules.add(("requires", a, b))

    for a, b in product.get("conflicts", []):
        if (positive(index[a]), negative(index[b])) in steps and ("conflicts", a, b) not in rules:
            rules.add(("conflicts", a, b))
            rules.add(("conflicts", b, a))
            if a == b:
                reasons.append(f'Правило моделі забороняє деталь "{a}".')
            else:
                reasons.append(f'Несумісні деталі "{a}" і "{b}".')

    for a, b in product.get("at_least_one", []):
        if (negative(index[a]), positive(index[b])) in steps and ("at_least_one", a, b) not in rules:
            rules.add(("at_least_one", a, b))
            rules.add(("at_least_one", b, a))
            if a == b:
                reasons.append(f"За правилами моделі деталь '{a}' обов'язкова.")
            else:
                reasons.append(f'Потрібна хоча б одна з деталей "{a}" і "{b}".')

    wanted = set(wanted)
    for name in forbidden:
        i = index[name]
        if (positive(i), negative(i)) in steps:
            if name in wanted:
                reasons.append(f'Одночасно "Хочу" і "Не хочу" для деталі "{name}".')
            else:
                reasons.append(f'Ви заборонили деталь "{name}", яка потрібна за інших вибраних умов.')
    return parts, rules, reasons


def arrange_graph(graph, rows, nodes, lines):
    """Після зміни розміру вікна пересуваємо наявні прямокутники і лінії."""
    columns = max(map(len, rows), default=1)
    width = max(graph.winfo_width() - 4, columns * 207)
    height = graph.winfo_height() - 4
    spacing = max(60, min(105, height // max(1, len(rows))))
    graph.configure(scrollregion=(0, 0, width, len(rows) * spacing))

    # Половина ширини і висоти прямокутника з назвою деталі.
    w, h = 92, 21
    positions = {}
    for i, row in enumerate(rows):
        y = i * spacing + spacing // 2
        for j, name in enumerate(row):
            x = int((j + 0.5) * width / len(row))
            positions[name] = (x, y)
            box, text, label = nodes[name]
            graph.coords(box, x - w, y - h, x + w, y + h)
            graph.coords(text, x, y)

    offsets = {}
    for (rule, a, b), line in lines.items():
        x, y = positions[a]
        u, v = positions[b]
        # Розносимо лінії, якщо між двома деталями є декілька правил.
        pair = frozenset((a, b))
        shift = offsets.get(pair, 0)
        offsets[pair] = shift + 9
        if y != v:
            x += shift
            u += shift
            dy = h if y < v else -h
            middle = (y + v) // 2
            graph.coords(line, x, y + dy, x, middle, u, middle, u, v - dy)
        elif a == b:
            x += 3 * shift
            graph.coords(line, x - 12, y - h, x, y - 37, x + 12, y - h)
        elif abs(x - u) > 350:
            graph.coords(line, x, y - h, x, y - 29, u, y - 29, u, y - h)
        else:
            dx = w if x < u else -w
            graph.coords(line, x + dx, y + shift, u - dx, v + shift)


def run_gui(catalog, algorithm="tarjan"):
    """Збирає вибір у вікні та передає його до assemble_order."""
    import tkinter as tk
    from tkinter import ttk
    from tkinter.scrolledtext import ScrolledText

    from assembly import assemble_order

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

    # Галочки в таблиці, схема і кнопки виправлень працюють з тими ж BooleanVar.
    choices = {"add": {}, "without": {}}
    nodes = {}
    lines = {}
    rows = []
    fix_vars = []
    buttons = [ttk.Button(fixes, command=lambda: apply_fix(0)),
               ttk.Button(fixes, command=lambda: apply_fix(1))]

    def toggle(event):
        # І прямокутник, і напис мають однакову назву деталі.
        name = graph.gettags("current")[1]
        field = "add" if event.num == 1 else "without"
        var = choices[field][name]
        var.set(not var.get())
        check_order()

    def apply_fix(i):
        if i < len(fix_vars):
            fix_vars[i].set(False)
            check_order()

    def show_fixes(suggestions):
        fix_vars.clear()
        for button in buttons:
            button.pack_forget()
        fixes.grid_remove()
        if suggestions:
            fixes.grid()
        for i, change in enumerate(suggestions):
            field = change["remove_from"]
            name = change["part"]
            fix_vars.append(choices[field][name])
            action = "Зняти вимогу" if field == "add" else "Зняти заборону"
            buttons[i].configure(text=f"F{i+1}: {action} - {name}")
            buttons[i].pack(side="left", padx=(0, 8), pady=3)

    def check_order():
        product = products[product_var.get()]
        wanted = [name for name, var in choices["add"].items() if var.get()]
        forbidden = [name for name, var in choices["without"].items() if var.get()]
        result = assemble_order(catalog, product_var.get(), wanted, forbidden, algorithm,
                                suggest=True, with_paths=True)
        bad_parts, bad_rules = set(), set()
        added = dict(result["added"])
        report = []
        if result["ok"]:
            show_fixes([])
            total = len(wanted) + len(added)
            message = f"Можна зібрати. Замовлено: {len(wanted)}, додано: {len(added)}, усього: {total}."
            status.configure(text=message, foreground="darkgreen")
            for part in wanted:
                report.append(f"Замовлено: {part}")
            for part, reason in added.items():
                report.append(f"Додано: {part} - {reason}")
            for part in forbidden:
                report.append(f"Не встановлювати: {part}")
        else:
            info = result["suggestions"]
            show_fixes(info["changes"])
            bad_parts, bad_rules, reasons = conflict_info(product, result["paths"], wanted, forbidden)
            message = reasons[0] if reasons else "Конфлікт умов."
            if not info["catalog_ok"]:
                message = "Правила моделі суперечливі навіть без побажань."
            elif not info["changes"]:
                message += " Однієї зміни недостатньо."
            elif len(reasons) > 1:
                message += " Решта причин наведені нижче."
            status.configure(text=message, foreground="firebrick")
            # Читаємо залежності згори вниз, як на схемі.
            for row in rows:
                for a in row:
                    for b in product.get("requires", {}).get(a, []):
                        if ("requires", a, b) in bad_rules:
                            report.append(f"{a} потребує {b}.")
            report.extend(reasons)
            report.append("")
            report.extend(result["explanation"])

        result_box.configure(state="normal")
        result_box.delete("1.0", "end")
        result_box.insert("1.0", "\n".join(report))
        result_box.configure(state="disabled")

        highlight(added, bad_parts, bad_rules)

    def highlight(added, bad_parts, bad_rules):
        for name, (box, text, label) in nodes.items():
            if choices["add"][name].get():
                color = "#d9f3d9"
            elif choices["without"][name].get():
                color = "#fff0ba"
            elif name in added:
                color = "#dcecff"
            else:
                color = "white"
            bad = name in bad_parts
            label.configure(foreground="firebrick" if bad else "")
            graph.itemconfigure(box, fill=color, outline="firebrick" if bad else "#666666",
                                width=3 if bad else 1)
        for edge, line in lines.items():
            bad = edge in bad_rules
            graph.itemconfigure(line, fill="firebrick" if bad else "#666666", width=3 if bad else 2)

    def show_components(event=None):
        product = products[product_var.get()]
        canvas.yview_moveto(0)
        graph.yview_moveto(0)
        graph.xview_moveto(0)
        for child in parts_list.winfo_children():
            child.destroy()
        graph.delete("all")
        nodes.clear()
        lines.clear()
        for field in choices:
            choices[field].clear()

        groups, edges = model_graph(product)
        rows.clear()
        rows.extend(groups)
        dash = {"requires": (), "conflicts": (6, 3), "at_least_one": (2, 3)}
        for rule, a, b in edges:
            arrow = "last" if rule == "requires" else "none"
            lines[rule, a, b] = graph.create_line(0, 0, 0, 0, smooth=True, dash=dash[rule], arrow=arrow)

        for col, title in enumerate(("Деталь", "Хочу", "Не хочу")):
            ttk.Label(parts_list, text=title).grid(row=0, column=col, padx=8)
        for i, name in enumerate(product["components"], 1):
            label = ttk.Label(parts_list, text=name)
            label.grid(row=i, column=0, sticky="w", padx=8, pady=2)
            for col, field in enumerate(("add", "without"), 1):
                var = tk.BooleanVar()
                choices[field][name] = var
                ttk.Checkbutton(parts_list, variable=var, command=check_order).grid(row=i, column=col)
            box = graph.create_rectangle(0, 0, 0, 0, tags=("part", name))
            text = graph.create_text(0, 0, text=name, width=180, justify="center",
                                     font=("TkDefaultFont", 10), tags=("part", name))
            nodes[name] = (box, text, label)
        arrange_graph(graph, rows, nodes, lines)
        check_order()

    def clear_order():
        for field in choices.values():
            for var in field.values():
                var.set(False)
        check_order()

    graph.tag_bind("part", "<Button-1>", toggle)
    graph.tag_bind("part", "<Button-3>", toggle)
    graph.bind("<Configure>", lambda event: arrange_graph(graph, rows, nodes, lines))
    product_box.bind("<<ComboboxSelected>>", show_components)
    ttk.Button(frame, text="Очистити", command=clear_order).grid(row=0, column=0, sticky="e")
    window.bind("<F1>", lambda event: apply_fix(0))
    window.bind("<F2>", lambda event: apply_fix(1))
    show_components()
    window.mainloop()
