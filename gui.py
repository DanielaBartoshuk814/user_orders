"""Графічний інтерфейс Tkinter для перевірки замовлення."""


def run_gui(catalog):
    """Збирає вибір у вікні та передає його до assemble_order."""
    import tkinter as tk
    from tkinter import ttk

    from assembly import assemble_order, format_result

    products = catalog["products"]
    if not products:
        raise ValueError("у каталозі немає моделей для графічного інтерфейсу")

    window = tk.Tk()
    window.title("Збірка замовлення")
    window.minsize(760, 560)
    product_var = tk.StringVar(value=next(iter(products)))

    frame = ttk.Frame(window, padding=12)
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text="Товар:").grid(row=0, column=0, sticky="w")
    product_box = ttk.Combobox(frame, textvariable=product_var,
                               values=list(products), state="readonly", width=38)
    product_box.grid(row=0, column=1, sticky="ew", padx=8, pady=4)

    parts_frame = ttk.LabelFrame(frame, text="Деталі та побажання")
    parts_frame.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=8)
    canvas = tk.Canvas(parts_frame, height=210, highlightthickness=0)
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

    def show_components(*_):
        for child in parts_list.grid_slaves():
            if int(child.grid_info().get("row", 0)) > 0:
                child.destroy()
        wanted_vars.clear()
        forbidden_vars.clear()
        product = products[product_var.get()]
        for row, name in enumerate(product["components"], 1):
            wanted_var = tk.BooleanVar(value=False)
            forbidden_var = tk.BooleanVar(value=False)
            wanted_vars[name] = wanted_var
            forbidden_vars[name] = forbidden_var
            ttk.Label(parts_list, text=name).grid(row=row, column=0, sticky="w", padx=8, pady=2)
            ttk.Checkbutton(parts_list, variable=wanted_var).grid(row=row, column=1, padx=20)
            ttk.Checkbutton(parts_list, variable=forbidden_var).grid(row=row, column=2, padx=24)

    product_box.bind("<<ComboboxSelected>>", show_components)
    show_components()

    result_box = tk.Text(frame, height=12, wrap="word", state="disabled")
    result_box.grid(row=3, column=0, columnspan=2, sticky="nsew", pady=8)

    def check_order():
        wanted = [name for name, var in wanted_vars.items() if var.get()]
        forbidden = [name for name, var in forbidden_vars.items() if var.get()]
        result = assemble_order(catalog, product_var.get(), wanted, forbidden, "tarjan")
        result_box.configure(state="normal")
        result_box.delete("1.0", "end")
        result_box.insert("1.0", format_result(result))
        result_box.configure(state="disabled")

    ttk.Button(frame, text="Перевірити замовлення", command=check_order).grid(
        row=2, column=0, columnspan=2, pady=4)
    frame.columnconfigure(1, weight=1)
    frame.rowconfigure(1, weight=1)
    frame.rowconfigure(3, weight=1)
    window.mainloop()
