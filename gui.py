"""Графічний інтерфейс Tkinter для перевірки замовлення."""


def run_gui(catalog, algorithm="tarjan"):
    """Збирає вибір у вікні та передає його до assemble_order."""
    import tkinter as tk
    from tkinter import ttk
    from tkinter.scrolledtext import ScrolledText

    from assembly import assemble_order, format_result

    products = catalog["products"]
    if not products:
        raise ValueError("у каталозі немає моделей для графічного інтерфейсу")

    try:
        window = tk.Tk()
    except tk.TclError as error:
        raise ValueError("Не вдалося відкрити вікно Tkinter. Скористайтеся режимом --product.") from error
    window.title("Збірка замовлення")
    window.minsize(930, 560)
    product_var = tk.StringVar(value=next(iter(products)))

    frame = ttk.Frame(window, padding=12)
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text="Товар:").grid(row=0, column=0, sticky="w")
    product_box = ttk.Combobox(frame, textvariable=product_var,
                               values=list(products), state="readonly", width=38)
    product_box.grid(row=0, column=0, sticky="e", padx=8, pady=4)

    parts_frame = ttk.LabelFrame(frame, text="Деталі та побажання")
    parts_frame.grid(row=1, column=0, sticky="nsew", pady=8)
    canvas = tk.Canvas(parts_frame, width=420, height=310, highlightthickness=0)
    scrollbar = ttk.Scrollbar(parts_frame, orient="vertical", command=canvas.yview)
    parts_list = ttk.Frame(canvas)
    parts_list.bind(
        "<Configure>",
        lambda event: canvas.configure(scrollregion=canvas.bbox("all")),
    )
    canvas.create_window((0, 0), window=parts_list, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    ttk.Label(parts_list, text="Деталь").grid(row=0, column=0, sticky="w", padx=8)
    ttk.Label(parts_list, text="Хочу").grid(row=0, column=1, padx=8)
    ttk.Label(parts_list, text="Не хочу").grid(row=0, column=2, padx=8)
    wanted_vars = {}
    forbidden_vars = {}

    graph_frame = ttk.LabelFrame(frame, text="Зв’язки деталі")
    graph_frame.grid(row=1, column=1, sticky="nsew", padx=(8, 0), pady=8)
    graph = tk.Canvas(graph_frame, width=440, height=300, bg="white")
    scroll = ttk.Scrollbar(graph_frame, command=graph.yview)
    graph.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    graph.pack(fill="both", expand=True)

    def draw_graph(name):
        graph.delete("all")
        product = products[product_var.get()]
        links = []
        for part, dependencies in product.get("requires", {}).items():
            if part == name:
                for other in dependencies:
                    links.append((other, "потребує", "last"))
            elif name in dependencies:
                links.append((part, "потрібна для", "first"))

        for a, b in product.get("conflicts", []):
            if name in (a, b):
                links.append((b if name == a else a, "несумісні", "none"))
        for a, b in product.get("at_least_one", []):
            if name in (a, b):
                links.append((b if name == a else a, "хоча б одна", "none"))

        # Зліва вибрана деталь, справа її сусіди.
        middle = max(1, len(links)) * 42 + 8
        graph.create_rectangle(5, middle-30, 165, middle+30)
        graph.create_text(85, middle, text=name, width=155, justify="center")
        if not links:
            graph.create_text(310, middle, text="Немає зв’язків")

        for i, (other, rule, arrow) in enumerate(links):
            y = 50 + 84 * i
            color = "red" if rule == "несумісні" else "black"
            graph.create_line(165, middle, 275, y, arrow=arrow, fill=color)
            graph.create_text(355, y-30, text=rule, fill=color)
            graph.create_rectangle(275, y-20, 435, y+28)
            graph.create_text(355, y+4, text=other, width=155, justify="center", tags="neighbor")
        graph.configure(scrollregion=(0, 0, 440, 2 * middle))
        graph.yview_moveto(0)

    def open_neighbor(event):
        name = graph.itemcget("current", "text")
        draw_graph(name)

    graph.tag_bind("neighbor", "<Button-1>", open_neighbor)

    def clear_result():
        result_box.configure(state="normal")
        result_box.delete("1.0", "end")
        result_box.configure(state="disabled")
        status.configure(text="")

    def show_components(*_):
        clear_result()
        canvas.yview_moveto(0)
        for child in parts_list.grid_slaves():
            if int(child.grid_info().get("row", 0)) > 0:
                child.destroy()
        wanted_vars.clear()
        forbidden_vars.clear()
        product = products[product_var.get()]
        graph.delete("all")
        for row, name in enumerate(product["components"], 1):
            wanted_var = tk.BooleanVar(value=False)
            forbidden_var = tk.BooleanVar(value=False)
            wanted_vars[name] = wanted_var
            forbidden_vars[name] = forbidden_var
            label = ttk.Label(parts_list, text=name, cursor="hand2")
            label.grid(row=row, column=0, sticky="w", padx=8, pady=2)
            label.bind("<Button-1>", lambda event, part=name: draw_graph(part))
            command = lambda part=name: check_order(part)
            ttk.Checkbutton(parts_list, variable=wanted_var, command=command).grid(row=row, column=1)
            ttk.Checkbutton(parts_list, variable=forbidden_var, command=command).grid(row=row, column=2)
        # Для прикладу одразу показуємо деталь із залежностями.
        if product["components"]:
            first = product["components"][0]
            for name, dependencies in product.get("requires", {}).items():
                if dependencies:
                    first = name
                    break
            draw_graph(first)

    product_box.bind("<<ComboboxSelected>>", show_components)
    status = ttk.Label(frame, text="")
    status.grid(row=2, column=1, sticky="w", padx=12)
    result_box = ScrolledText(frame, height=12, wrap="word", state="disabled",
                              font="TkDefaultFont", padx=10, pady=8)
    result_box.grid(row=3, column=0, columnspan=2, sticky="nsew", pady=8)

    def check_order(name):
        draw_graph(name)
        wanted = [name for name, var in wanted_vars.items() if var.get()]
        forbidden = [name for name, var in forbidden_vars.items() if var.get()]
        result = assemble_order(catalog, product_var.get(), wanted, forbidden, algorithm, suggest=True)
        clear_result()
        if result["ok"]:
            status.configure(text="Можна зібрати", foreground="#137353")
        else:
            status.configure(text="Конфлікт умов", foreground="#a83224")
        result_box.configure(state="normal")
        result_box.insert("1.0", format_result(result))
        result_box.configure(state="disabled")

    show_components()
    ttk.Button(frame, text="Очистити", command=show_components).grid(row=2, column=0, sticky="w")
    ttk.Label(frame, text="Натисніть на назву деталі, щоб побачити її зв’язки.").grid(
        row=0, column=1, sticky="e", padx=8)
    frame.columnconfigure(1, weight=1)
    frame.rowconfigure(1, weight=1)
    frame.rowconfigure(3, weight=1)
    window.mainloop()
