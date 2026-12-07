import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import requests
import datetime

API = "http://127.0.0.1:8000"

def safe_get(url, **kwargs):
    try:
        r = requests.get(url, timeout=5, **kwargs)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.ConnectionError:
        messagebox.showerror("Ошибка", "Сервер не запущен.\nЗапустите: python run.py -> 1")
    except Exception as e:
        messagebox.showerror("Ошибка", str(e))
    return None

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Учёт товаров на складе")
        
        # Начальный размер маленький
        self.geometry("450x550")
        
        # Центрируем окно на экране
        self.update_idletasks()
        width, height = 450, 550
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')

        # Меню
        menubar = tk.Menu(self)
        self.config(menu=menubar)
        m_file = tk.Menu(menubar, tearoff=0)
        m_file.add_command(label="Выход", command=self.destroy)
        menubar.add_cascade(label="Файл", menu=m_file)

        # Контейнер для экранов
        self.container = tk.Frame(self)
        self.container.pack(fill="both", expand=True)

        # --- Статус бар ---
        self.status = tk.Label(self, text="Подключение к API...", anchor="w", relief="sunken", bd=1)
        self.status.pack(fill="x", side="bottom")
        self.update_status()

        self.frames = {}
        for F in (MainMenu, ProductsTab, SuppliersTab, OperationsTab, ReportsTab):
            frame = F(self.container, self)
            self.frames[F] = frame
            frame.grid(row=0, column=0, sticky="nsew")

        self.container.grid_rowconfigure(0, weight=1)
        self.container.grid_columnconfigure(0, weight=1)

        self.show_frame(MainMenu)

    def show_frame(self, cont):
        frame = self.frames[cont]
        frame.tkraise()
        self.update_status()
        
        if hasattr(frame, 'load'):
            frame.load()

        # Логика размера окна
        if cont == MainMenu:
            self.geometry("450x550")
            self.resizable(False, False)
        elif cont == ReportsTab:
            self.geometry("600x400")
            self.resizable(False, False)
        else:
            self.geometry("1000x650")
            self.resizable(True, True)

    def update_status(self):
        prods = safe_get(f"{API}/products")
        ops = safe_get(f"{API}/operations")
        sup = safe_get(f"{API}/suppliers")
        
        if prods is not None and ops is not None and sup is not None:
            total = len(prods) + len(ops) + len(sup)
            self.status.config(text=f"Подключено к API: 127.0.0.1:8000 | Всего записей в БД: {total}")
        else:
            self.status.config(text="Ошибка подключения к API!")

# ---------- ГЛАВНОЕ МЕНЮ ----------
class MainMenu(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        
        tk.Label(self, text="Учёт товаров на складе", font=("Arial", 20, "bold")).pack(pady=(40, 10))
        tk.Label(self, text="Выберите раздел для работы:", font=("Arial", 12)).pack(pady=(0, 20))

        btn_style = {"width": 25, "font": ("Arial", 12), "pady": 8}
        tk.Button(self, text="📦 Товары", command=lambda: controller.show_frame(ProductsTab), **btn_style).pack(pady=5)
        tk.Button(self, text="🚚 Поставщики", command=lambda: controller.show_frame(SuppliersTab), **btn_style).pack(pady=5)
        tk.Button(self, text="🔄 Операции", command=lambda: controller.show_frame(OperationsTab), **btn_style).pack(pady=5)
        tk.Button(self, text="📊 Отчёты", command=lambda: controller.show_frame(ReportsTab), **btn_style).pack(pady=5)
        tk.Button(self, text="Выход", command=controller.destroy, bg="#ffcccc", width=15).pack(pady=20)

# ---------- БАЗОВЫЙ СПИСОК ----------
class ListTab(tk.Frame):
    columns = ()
    headers = ()

    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        
        self.top = tk.Frame(self)
        self.top.pack(fill="x", padx=10, pady=10)
        
        tk.Button(self.top, text="⬅ Назад", command=lambda: controller.show_frame(MainMenu), font=("Arial", 10, "bold")).pack(side="left", padx=(0, 20))
        tk.Button(self.top, text="Добавить", command=self.on_add).pack(side="left", padx=2)
        tk.Button(self.top, text="Изменить", command=self.on_edit).pack(side="left", padx=2)
        tk.Button(self.top, text="Удалить", command=self.on_delete).pack(side="left", padx=2)
        tk.Button(self.top, text="Обновить", command=self.refresh_data).pack(side="left", padx=2)

        # --- ДОБАВЛЕНА ПРОВЕРКА ---
        # Если в классе (например, OperationsTab) есть флаг hide_search = True, 
        # то мы НЕ создаем поле Поиск и кнопку Найти.
        if not getattr(self, "hide_search", False):
            tk.Label(self.top, text="Поиск:").pack(side="left", padx=(20, 5))
            self.search_var = tk.StringVar()
            tk.Entry(self.top, textvariable=self.search_var, width=20).pack(side="left")
            tk.Button(self.top, text="Найти", command=self.refresh_data).pack(side="left", padx=5)
        else:
            # Если поле скрыто, создадим пустую переменную, чтобы программа не упала
            self.search_var = tk.StringVar()
        # ---------------------------

        table_frame = tk.Frame(self)
        table_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        self.tree = ttk.Treeview(table_frame, columns=self.columns, show="headings")
        for c, h in zip(self.columns, self.headers):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=120)
        
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        self.tree.bind("<Double-1>", lambda e: self.on_edit())

    def refresh_data(self):
        self.load()
        self.controller.update_status()

    def get_selected_id(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Внимание", "Выберите запись в таблице")
            return None
        return int(self.tree.item(sel[0])["values"][0])

    def on_add(self): pass
    def on_edit(self): pass
    def on_delete(self): pass
    def load(self): pass

# ---------- ТОВАРЫ ----------
class ProductsTab(ListTab):
    columns = ("id", "name", "unit", "price", "remainder", "description")
    headers = ("Код", "Наименование", "Ед.", "Цена", "Остаток", "Описание")

    def __init__(self, parent, controller):
        super().__init__(parent, controller)
        tk.Button(self.top, text="Создать приход/расход", command=self.on_create_operation, bg="#fff3cd").pack(side="left", padx=15)

    def on_create_operation(self):
        pid = self.get_selected_id()
        if pid:
            OperationForm(self, default_product_id=pid)

    def load(self):
        self.tree.delete(*self.tree.get_children())
        data = safe_get(f"{API}/products", params={"search": self.search_var.get()})
        if not data: return
        
        remainders = safe_get(f"{API}/remainders") or []
        rem_dict = {r["id"]: r["remainder"] for r in remainders}
        
        for p in data:
            rem = rem_dict.get(p["id"], 0)
            self.tree.insert("", "end", values=(p["id"], p["name"], p["unit"], p["price"], rem, p["description"]))

    def on_add(self): ProductForm(self)
    def on_edit(self):
        pid = self.get_selected_id()
        if pid:
            data = safe_get(f"{API}/products/{pid}")
            if data: ProductCard(self, data)
    def on_delete(self):
        pid = self.get_selected_id()
        if pid and messagebox.askyesno("Удаление", "Удалить товар?"):
            requests.delete(f"{API}/products/{pid}")
            self.refresh_data()

class ProductCard(tk.Toplevel):
    def __init__(self, parent, data):
        super().__init__(parent)
        self.parent = parent
        self.data = data
        self.title("Карточка товара")
        self.geometry("400x280")
        self.resizable(False, False)

        f = tk.Frame(self, padx=15, pady=15)
        f.pack(fill="both", expand=True)

        for i, (label, key) in enumerate([("Код:", "id"), ("Наименование:", "name"), ("Ед. измерения:", "unit"), ("Цена:", "price"), ("Описание:", "description")]):
            tk.Label(f, text=label).grid(row=i, column=0, sticky="e", pady=5)
            tk.Label(f, text=str(data.get(key, ""))).grid(row=i, column=1, sticky="w", padx=10)

        btn_frame = tk.Frame(self)
        btn_frame.pack(fill="x", side="bottom", pady=10, padx=15)
        tk.Button(btn_frame, text="Редактировать", command=self.edit).pack(side="left")
        tk.Button(btn_frame, text="Закрыть", command=self.destroy).pack(side="right")

    def edit(self):
        self.destroy()
        ProductForm(self.parent, self.data)

class ProductForm(tk.Toplevel):
    def __init__(self, parent, data=None):
        super().__init__(parent)
        self.parent = parent
        self.data = data or {}
        self.title("Товар")
        self.geometry("400x250")
        self.resizable(False, False)

        self.vars = {
            "name": tk.StringVar(value=self.data.get("name", "")),
            "unit": tk.StringVar(value=self.data.get("unit", "")),
            "price": tk.StringVar(value=str(self.data.get("price", ""))),
            "description": tk.StringVar(value=self.data.get("description", "")),
        }
        
        f = tk.Frame(self, padx=15, pady=15)
        f.pack(fill="both", expand=True)
        
        tk.Label(f, text="Наименование*:").grid(row=0, column=0, sticky="e", pady=5)
        tk.Entry(f, textvariable=self.vars["name"], width=30).grid(row=0, column=1, padx=5, pady=5)
        tk.Label(f, text="Ед. изм.*:").grid(row=1, column=0, sticky="e", pady=5)
        tk.Entry(f, textvariable=self.vars["unit"], width=30).grid(row=1, column=1, padx=5, pady=5)
        tk.Label(f, text="Цена*:").grid(row=2, column=0, sticky="e", pady=5)
        tk.Entry(f, textvariable=self.vars["price"], width=30).grid(row=2, column=1, padx=5, pady=5)
        tk.Label(f, text="Описание:").grid(row=3, column=0, sticky="e", pady=5)
        tk.Entry(f, textvariable=self.vars["description"], width=30).grid(row=3, column=1, padx=5, pady=5)

        tk.Button(f, text="Сохранить", command=self.save).grid(row=10, column=0, pady=15)
        tk.Button(f, text="Отмена", command=self.destroy).grid(row=10, column=1)

    def save(self):
        data = {k: v.get() for k, v in self.vars.items()}
        try:
            data["price"] = float(data["price"] or 0)
        except ValueError:
            return messagebox.showerror("Ошибка", "Цена должна быть числом")
        if not data["name"] or not data["unit"]:
            return messagebox.showerror("Ошибка", "Заполните обязательные поля")

        try:
            if self.data.get("id"):
                requests.put(f"{API}/products/{self.data['id']}", json=data)
            else:
                requests.post(f"{API}/products", json=data)
            self.parent.refresh_data()
            self.destroy()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

# ---------- ПОСТАВЩИКИ ----------
class SuppliersTab(ListTab):
    columns = ("id", "name", "address", "phone")
    headers = ("Код", "Наименование", "Адрес", "Телефон")

    def load(self):
        self.tree.delete(*self.tree.get_children())
        data = safe_get(f"{API}/suppliers", params={"search": self.search_var.get()})
        if data:
            for s in data:
                self.tree.insert("", "end", values=(s["id"], s["name"], s["address"], s["phone"]))

    def on_add(self): SupplierForm(self)
    def on_edit(self):
        sid = self.get_selected_id()
        if sid: SupplierForm(self, safe_get(f"{API}/suppliers/{sid}"))
    def on_delete(self):
        sid = self.get_selected_id()
        if sid and messagebox.askyesno("Удаление", "Удалить поставщика?"):
            requests.delete(f"{API}/suppliers/{sid}"); self.refresh_data()

class SupplierForm(tk.Toplevel):
    def __init__(self, parent, data=None):
        super().__init__(parent)
        self.parent = parent; self.data = data or {}
        self.title("Поставщик")
        self.geometry("350x200")

        self.vars = {
            "name": tk.StringVar(value=self.data.get("name", "")),
            "address": tk.StringVar(value=self.data.get("address", "")),
            "phone": tk.StringVar(value=self.data.get("phone", "")),
        }
        
        f = tk.Frame(self, padx=15, pady=15); f.pack(fill="both", expand=True)
        for i, (k, l) in enumerate({"name": "Наименование*:", "address": "Адрес:", "phone": "Телефон:"}.items()):
            tk.Label(f, text=l).grid(row=i, column=0, sticky="e", pady=5)
            tk.Entry(f, textvariable=self.vars[k], width=30).grid(row=i, column=1, padx=5, pady=5)

        tk.Button(f, text="Сохранить", command=self.save).grid(row=10, column=0, pady=15)
        tk.Button(f, text="Отмена", command=self.destroy).grid(row=10, column=1)

    def save(self):
        data = {k: v.get() for k, v in self.vars.items()}
        if not data["name"]: return messagebox.showerror("Ошибка", "Введите наименование")
        if self.data.get("id"): requests.put(f"{API}/suppliers/{self.data['id']}", json=data)
        else: requests.post(f"{API}/suppliers", json=data)
        self.parent.refresh_data(); self.destroy()

# ---------- ОПЕРАЦИИ ----------
class OperationsTab(ListTab):
    columns = ("id", "op_date", "op_type", "product_name", "supplier_name", "quantity", "price")
    headers = ("Код", "Дата", "Тип", "Товар", "Поставщик", "Кол-во", "Цена")
    
    hide_search = True

    def __init__(self, parent, controller):
        self.filter_type = tk.StringVar(value="Все")
        self.date_from = tk.StringVar()
        self.date_to = tk.StringVar()
        self.filter_product = tk.StringVar(value="Все")
        self.filter_supplier = tk.StringVar(value="Все")
        
        super().__init__(parent, controller)

        products = safe_get(f"{API}/products") or []
        suppliers = safe_get(f"{API}/suppliers") or []
        self.prod_names = ["Все"] + [p["name"] for p in products]
        self.sup_names = ["Все"] + [s["name"] for s in suppliers]

        # Убираем поиск, если он есть
        for widget in self.top.winfo_children():
            if isinstance(widget, tk.Label) and widget.cget("text") == "Поиск:":
                widget.destroy()
        
        # Добавляем кнопки операций
        tk.Button(self.top, text="Печать накладной", command=self.on_print_receipt, bg="#e0f0e0").pack(side="left", padx=5)
        tk.Button(self.top, text="📦 В архив", command=self.on_archive, bg="#e0e0e0").pack(side="left", padx=5)
        tk.Button(self.top, text="🗄️ Посмотреть архив", command=self.show_archive).pack(side="left", padx=5)

        filter_frame = tk.Frame(self)
        filter_frame.pack(fill="x", padx=10, pady=(0, 5))

        row1 = tk.Frame(filter_frame); row1.pack(fill="x", pady=2)
        tk.Label(row1, text="Тип операции:").pack(side="left")
        ttk.Combobox(row1, textvariable=self.filter_type, values=["Все", "приход", "расход"], width=10, state="readonly").pack(side="left", padx=5)
        tk.Label(row1, text="Товар:").pack(side="left", padx=(15, 0))
        ttk.Combobox(row1, textvariable=self.filter_product, values=self.prod_names, width=20, state="readonly").pack(side="left", padx=5)

        row2 = tk.Frame(filter_frame); row2.pack(fill="x", pady=2)
        tk.Label(row2, text="Поставщик:").pack(side="left")
        ttk.Combobox(row2, textvariable=self.filter_supplier, values=self.sup_names, width=20, state="readonly").pack(side="left", padx=5)
        tk.Label(row2, text="Дата с:").pack(side="left", padx=(15, 0))
        tk.Entry(row2, textvariable=self.date_from, width=12).pack(side="left", padx=5)
        tk.Label(row2, text="по:").pack(side="left")
        tk.Entry(row2, textvariable=self.date_to, width=12).pack(side="left", padx=5)
        tk.Button(row2, text="Применить", command=self.refresh_data).pack(side="left", padx=10)
        tk.Button(row2, text="Сброс", command=self.reset_filters).pack(side="left")

        self.stats_label = tk.Label(self, text="", font=("Arial", 10, "bold"), fg="blue", anchor="w")
        self.stats_label.pack(fill="x", padx=10, pady=(0, 5))

    def reset_filters(self):
        self.filter_type.set("Все")
        self.filter_product.set("Все")
        self.filter_supplier.set("Все")
        self.date_from.set("")
        self.date_to.set("")
        self.refresh_data()

    def load(self):
        self.tree.delete(*self.tree.get_children())
        params = {}
        
        date_from = self.date_from.get().strip()
        date_to = self.date_to.get().strip()
        
        if date_from:
            try:
                datetime.datetime.strptime(date_from, "%Y-%m-%d")
                params["date_from"] = date_from
            except ValueError:
                messagebox.showerror("Неверный формат даты", "Дата в поле 'Дата с' должна быть в формате ГГГГ-ММ-ДД.")
                return
                
        if date_to:
            try:
                datetime.datetime.strptime(date_to, "%Y-%m-%d")
                params["date_to"] = date_to
            except ValueError:
                messagebox.showerror("Неверный формат даты", "Дата в поле 'Дата по' должна быть в формате ГГГГ-ММ-ДД.")
                return

        if self.filter_type.get() and self.filter_type.get() != "Все":
            params["op_type"] = self.filter_type.get()

        data = safe_get(f"{API}/operations", params=params)
        
        if data is not None:
            total_in, total_out, count = 0, 0, 0
            for o in data:
                if self.filter_product.get() != "Все" and o["product_name"] != self.filter_product.get():
                    continue
                if self.filter_supplier.get() != "Все":
                    sup_name = o.get("supplier_name") or "-"
                    if sup_name != self.filter_supplier.get():
                        continue

                count += 1
                supplier_name = o.get("supplier_name") or "-"
                price_val = f"{o['price']:.2f}" if o.get("price") is not None else "-"
                
                self.tree.insert("", "end", values=(o["id"], o["op_date"], o["op_type"], o["product_name"], supplier_name, o["quantity"], price_val))
                
                if o["op_type"] == "приход": total_in += o["quantity"]
                elif o["op_type"] == "расход": total_out += o["quantity"]
            
            self.stats_label.config(text=f"Найдено операций: {count} | Всего приход: {total_in} | Всего расход: {total_out}")
        else:
            self.stats_label.config(text="Ошибка загрузки данных", fg="red")

    def on_add(self): OperationForm(self)
    def on_edit(self):
        oid = self.get_selected_id()
        if oid: 
            data = safe_get(f"{API}/operations/{oid}")
            if data: OperationForm(self, data)
    def on_delete(self):
        oid = self.get_selected_id()
        if oid and messagebox.askyesno("Удаление", "Удалить операцию?"):
            requests.delete(f"{API}/operations/{oid}")
            self.refresh_data()

    def on_print_receipt(self):
        oid = self.get_selected_id()
        if not oid: return
        try:
            r = requests.get(f"{API}/reports/receipt/{oid}", timeout=10)
            r.raise_for_status()
            path = filedialog.asksaveasfilename(defaultextension=".docx", initialfile=f"receipt_{oid}.docx")
            if path:
                with open(path, "wb") as f: f.write(r.content)
                messagebox.showinfo("Готово", "Накладная сохранена!")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def on_archive(self):
        oid = self.get_selected_id()
        if not oid: return
        
        if messagebox.askyesno("Архивация", "Перенести выбранную операцию в архив?\nЕё нельзя будет удалить или изменить."):
            try:
                r = requests.post(f"{API}/operations/{oid}/archive")
                if r.status_code == 400:
                    return messagebox.showerror("Ошибка", r.json().get("detail"))
                self.refresh_data()
                messagebox.showinfo("Готово", "Операция перенесена в архив.")
            except Exception as e:
                messagebox.showerror("Ошибка", str(e))

    def show_archive(self):
        ArchiveWindow(self)

class OperationForm(tk.Toplevel):
    def __init__(self, parent, data=None, default_product_id=None):
        super().__init__(parent)
        self.parent = parent; self.data = data or {}
        self.title("Добавление / Редактирование операции")
        self.geometry("400x300")
        self.resizable(False, False)

        products = safe_get(f"{API}/products") or []
        suppliers = safe_get(f"{API}/suppliers") or []
        
        self.product_map = {f"{p['name']}": p["id"] for p in products}
        self.supplier_map = {f"{s['name']}": s["id"] for s in suppliers}

        self.op_type = tk.StringVar(value=self.data.get("op_type", "приход"))
        self.product = tk.StringVar()
        self.supplier = tk.StringVar()
        self.qty = tk.StringVar(value=str(self.data.get("quantity", "")))
        self.date = tk.StringVar(value=self.data.get("op_date") or datetime.date.today().isoformat())
        self.price = tk.StringVar(value=str(self.data.get("price", "")))

        for name, pid in self.product_map.items():
            if pid == self.data.get("product_id"): self.product.set(name)
        for name, sid in self.supplier_map.items():
            if sid == self.data.get("supplier_id"): self.supplier.set(name)

        if default_product_id:
            for name, pid in self.product_map.items():
                if pid == default_product_id:
                    self.product.set(name)
                    break

        f = tk.Frame(self, padx=15, pady=15); f.pack(fill="both", expand=True)
        
        self.type_cb = ttk.Combobox(f, textvariable=self.op_type, values=["приход", "расход"], state="readonly")
        self.product_cb = ttk.Combobox(f, textvariable=self.product, values=list(self.product_map.keys()), state="readonly")
        self.supplier_cb = ttk.Combobox(f, textvariable=self.supplier, values=list(self.supplier_map.keys()), state="readonly")
        
        rows = [
            ("Тип операции*:", self.type_cb),
            ("Товар*:", self.product_cb),
            ("Поставщик*:", self.supplier_cb),
            ("Цена закупки:", tk.Entry(f, textvariable=self.price)),
            ("Количество*:", tk.Entry(f, textvariable=self.qty)),
            ("Дата*:", tk.Entry(f, textvariable=self.date))
        ]
        
        for i, (label, widget) in enumerate(rows):
            tk.Label(f, text=label).grid(row=i, column=0, sticky="e", pady=5)
            widget.grid(row=i, column=1, padx=5, pady=5, sticky="ew")

        tk.Button(f, text="Сохранить", command=self.save).grid(row=10, column=0, pady=15)
        tk.Button(f, text="Отмена", command=self.destroy).grid(row=10, column=1)

        self.op_type.trace_add("write", self.on_type_change)
        self.on_type_change()

    def on_type_change(self, *args):
        if self.op_type.get() == "расход":
            self.supplier_cb.config(state="disabled")
            self.supplier.set("") 
        else:
            self.supplier_cb.config(state="readonly")

    def save(self):
        if not self.product.get(): 
            return messagebox.showerror("Ошибка", "Выберите товар")
        if self.op_type.get() == "приход" and not self.supplier.get():
            return messagebox.showerror("Ошибка", "Для прихода выберите поставщика")
        try:
            qty = int(self.qty.get())
            if qty <= 0: raise ValueError
        except ValueError: 
            return messagebox.showerror("Ошибка", "Количество должно быть положительным числом")

        data = {
            "op_type": self.op_type.get(),
            "product_id": self.product_map[self.product.get()],
            "supplier_id": self.supplier_map[self.supplier.get()] if self.op_type.get() == "приход" else None,
            "quantity": qty,
            "op_date": self.date.get(),
            "price": float(self.price.get()) if self.price.get() else None
        }
        
        try:
            if self.data.get("id"): 
                r = requests.put(f"{API}/operations/{self.data['id']}", json=data)
            else: 
                r = requests.post(f"{API}/operations", json=data)
                
            if r.status_code == 400:
                error_msg = r.json().get("detail", "Неизвестная ошибка")
                return messagebox.showerror("Отказано", error_msg)
                
            self.parent.refresh_data()
            self.destroy()
        except Exception as e:
            messagebox.showerror("Ошибка при сохранении", str(e))

# ---------- ОТЧЁТЫ ----------
class ReportsTab(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        top = tk.Frame(self); top.pack(fill="x", padx=10, pady=10)
        tk.Button(top, text="⬅ Назад", command=lambda: controller.show_frame(MainMenu), font=("Arial", 10, "bold")).pack(side="left")

        f = tk.LabelFrame(self, text="Формирование отчётов", padx=20, pady=20)
        f.pack(padx=40, pady=40, fill="x")

        tk.Button(f, text="Отчёт об остатках (.xlsx)", command=self.gen_stock, width=30).pack(pady=10)
        tk.Button(f, text="Акт инвентаризации (.pdf)", command=self.gen_inventory, width=30).pack(pady=10)

    def _download(self, url, default_name):
        try:
            r = requests.get(url, timeout=10)
            r.raise_for_status()
            path = filedialog.asksaveasfilename(defaultextension=default_name.split(".")[-1], initialfile=default_name)
            if path:
                with open(path, "wb") as f: f.write(r.content)
                messagebox.showinfo("Готово", f"Сохранено: {path}")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def gen_stock(self): self._download(f"{API}/reports/stock", "stock.xlsx")
    def gen_inventory(self): self._download(f"{API}/reports/inventory", "inventory.pdf")

class ArchiveWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.title("Архив операций")
        self.geometry("900x400")

        top = tk.Frame(self)
        top.pack(fill="x", padx=10, pady=5)
        tk.Button(top, text="♻️ Восстановить из архива", command=self.restore_operation, bg="#d4edda").pack(side="left")

        cols = ("id", "op_date", "archived_date", "op_type", "product_name", "supplier_name", "quantity", "price")
        headers = ("Код", "Дата опер.", "Дата архивации", "Тип", "Товар", "Поставщик", "Кол-во", "Цена")

        self.tree = ttk.Treeview(self, columns=cols, show="headings")
        for c, h in zip(cols, headers):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=100)
        
        self.tree.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.load_archive()

    def load_archive(self):
        self.tree.delete(*self.tree.get_children())
        data = safe_get(f"{API}/operations/archive")
        if data:
            for o in data:
                supplier = o.get("supplier_name") or "-"
                price = f"{o['price']:.2f}" if o.get("price") is not None else "-"
                self.tree.insert("", "end", values=(
                    o["id"], o["op_date"], o["archived_date"], 
                    o["op_type"], o["product_name"], supplier, 
                    o["quantity"], price
                ))

    def restore_operation(self):
        sel = self.tree.selection()
        if not sel:
            return messagebox.showwarning("Внимание", "Выберите запись в архиве")
            
        oid = int(self.tree.item(sel[0])["values"][0])
        
        if messagebox.askyesno("Восстановление", "Вернуть операцию из архива в активные?"):
            try:
                r = requests.post(f"{API}/operations/archive/{oid}/restore")
                if r.status_code == 400:
                    messagebox.showerror("Ошибка", r.json().get("detail"))
                else:
                    messagebox.showinfo("Готово", "Операция восстановлена!")
                    self.load_archive()
                    self.parent.refresh_data()
            except Exception as e:
                messagebox.showerror("Ошибка", str(e))

if __name__ == "__main__":
    App().mainloop()