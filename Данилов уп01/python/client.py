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
        self.title("Учёт товаров на складе - главное окно")
        self.geometry("1000x650")

        # Меню
        menubar = tk.Menu(self)
        self.config(menu=menubar)
        m_file = tk.Menu(menubar, tearoff=0)
        m_file.add_command(label="Выход", command=self.destroy)
        menubar.add_cascade(label="Файл", menu=m_file)
        
        m_help = tk.Menu(menubar, tearoff=0)
        m_help.add_command(label="О программе", command=lambda: messagebox.showinfo("О программе", "Учёт товаров v1.0"))
        menubar.add_cascade(label="Справка", menu=m_help)

        # --- Основной контейнер (разделен на левую панель и рабочую область) ---
        main_frame = tk.Frame(self)
        main_frame.pack(fill="both", expand=True)

        # Левая панель навигации
        sidebar = tk.Frame(main_frame, width=150, bg="#f0f0f0", relief="sunken", borderwidth=1)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False) # Фиксируем ширину

        # Правая рабочая область
        self.workspace = tk.Frame(main_frame, bg="white")
        self.workspace.pack(side="right", fill="both", expand=True)

        # Кнопки навигации
        self.btn_style = {"width": 15, "pady": 5}
        tk.Button(sidebar, text="Товары", command=lambda: self.show_tab("products"), **self.btn_style).pack(pady=(20, 5))
        tk.Button(sidebar, text="Поставщики", command=lambda: self.show_tab("suppliers"), **self.btn_style).pack(pady=5)
        tk.Button(sidebar, text="Операции", command=lambda: self.show_tab("operations"), **self.btn_style).pack(pady=5)
        tk.Button(sidebar, text="Отчёты", command=lambda: self.show_tab("reports"), **self.btn_style).pack(pady=5)

        # Статус бар (в самом низу окна)
        self.status = tk.Label(self, text="Подключено к API: 127.0.0.1:8000", anchor="w", relief="sunken", bd=1)
        self.status.pack(fill="x", side="bottom")

        # Инициализация вкладок (они будут скрыты, пока не вызовем show_tab)
        self.tabs = {
            "products": ProductsTab(self.workspace),
            "suppliers": SuppliersTab(self.workspace),
            "operations": OperationsTab(self.workspace),
            "reports": ReportsTab(self.workspace)
        }
        
        # Показываем товары по умолчанию
        self.show_tab("products")

    def show_tab(self, tab_name):
        # Скрываем все вкладки
        for tab in self.tabs.values():
            tab.pack_forget()
        # Показываем выбранную
        self.tabs[tab_name].pack(fill="both", expand=True)


# ---------- Базовый список ----------
class ListTab(tk.Frame):
    columns = ()
    headers = ()

    def __init__(self, parent):
        super().__init__(parent)
        
        # Панель инструментов
        top = tk.Frame(self)
        top.pack(fill="x", padx=10, pady=10)
        
        tk.Button(top, text="Добавить", command=self.on_add).pack(side="left", padx=2)
        tk.Button(top, text="Изменить", command=self.on_edit).pack(side="left", padx=2)
        tk.Button(top, text="Удалить", command=self.on_delete).pack(side="left", padx=2)
        tk.Button(top, text="Обновить", command=self.load).pack(side="left", padx=2)
        
        if hasattr(self, "on_print_receipt"):
            tk.Button(top, text="Печать накладной", command=self.on_print_receipt, bg="#e0f0e0").pack(side="left", padx=10)

        tk.Label(top, text="Поиск:").pack(side="left", padx=(30, 5))
        self.search_var = tk.StringVar()
        tk.Entry(top, textvariable=self.search_var, width=25).pack(side="left")
        tk.Button(top, text="Найти", command=self.load).pack(side="left", padx=5)

        # Таблица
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
        
        self.load()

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

# ---------- Товары ----------
class ProductsTab(ListTab):
    columns = ("id", "name", "unit", "price", "remainder", "description")
    headers = ("Код", "Наименование", "Ед.", "Цена", "Остаток", "Описание")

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
            if data: ProductCard(self, data) # Открываем карточку!
            
    def on_delete(self):
        pid = self.get_selected_id()
        if pid and messagebox.askyesno("Удаление", "Удалить товар?"):
            requests.delete(f"{API}/products/{pid}")
            self.load()

# ---------- Карточка товара (как на макете) ----------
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

        # Поля
        tk.Label(f, text="Код:").grid(row=0, column=0, sticky="e", pady=5)
        tk.Label(f, text=str(data["id"])).grid(row=0, column=1, sticky="w", padx=10)
        
        tk.Label(f, text="Наименование:").grid(row=1, column=0, sticky="e", pady=5)
        tk.Label(f, text=data["name"]).grid(row=1, column=1, sticky="w", padx=10)
        
        tk.Label(f, text="Ед. измерения:").grid(row=2, column=0, sticky="e", pady=5)
        tk.Label(f, text=data["unit"]).grid(row=2, column=1, sticky="w", padx=10)
        
        tk.Label(f, text="Цена:").grid(row=3, column=0, sticky="e", pady=5)
        tk.Label(f, text=str(data["price"])).grid(row=3, column=1, sticky="w", padx=10)
        
        tk.Label(f, text="Описание:").grid(row=4, column=0, sticky="e", pady=5)
        tk.Label(f, text=data["description"], wraplength=200, justify="left").grid(row=4, column=1, sticky="w", padx=10)

        # Кнопки
        btn_frame = tk.Frame(self)
        btn_frame.pack(fill="x", side="bottom", pady=10, padx=15)
        tk.Button(btn_frame, text="Редактировать", command=self.edit).pack(side="left")
        tk.Button(btn_frame, text="Закрыть", command=self.destroy).pack(side="right")

    def edit(self):
        self.destroy()
        ProductForm(self.parent, self.data)

# ---------- Форма товара ----------
class ProductForm(tk.Toplevel):
    def __init__(self, parent, data=None):
        super().__init__(parent)
        self.parent = parent
        self.data = data or {}
        self.title("Товар")
        self.geometry("400x250")

        self.vars = {
            "name": tk.StringVar(value=self.data.get("name", "")),
            "unit": tk.StringVar(value=self.data.get("unit", "")),
            "price": tk.StringVar(value=str(self.data.get("price", ""))),
            "description": tk.StringVar(value=self.data.get("description", "")),
        }
        
        f = tk.Frame(self, padx=15, pady=15)
        f.pack(fill="both", expand=True)
        
        row = 0
        for label, key in [("Наименование*:", "name"), ("Ед. изм.*:", "unit"), ("Цена*:", "price"), ("Описание:", "description")]:
            tk.Label(f, text=label).grid(row=row, column=0, sticky="e", pady=5)
            tk.Entry(f, textvariable=self.vars[key], width=30).grid(row=row, column=1, padx=5, pady=5)
            row += 1

        tk.Button(f, text="Сохранить", command=self.save).grid(row=10, column=0, pady=15)
        tk.Button(f, text="Отмена", command=self.destroy).grid(row=10, column=1)

    def save(self):
        data = {k: v.get() for k, v in self.vars.items()}
        try: data["price"] = float(data["price"] or 0)
        except ValueError: return messagebox.showerror("Ошибка", "Цена должна быть числом")
        
        if not data["name"] or not data["unit"]:
            return messagebox.showerror("Ошибка", "Заполните обязательные поля")

        if self.data.get("id"): requests.put(f"{API}/products/{self.data['id']}", json=data)
        else: requests.post(f"{API}/products", json=data)
        self.parent.load()
        self.destroy()

# ---------- Поставщики ----------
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
            requests.delete(f"{API}/suppliers/{sid}")
            self.load()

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
        self.parent.load(); self.destroy()

# ---------- Операции ----------
class OperationsTab(ListTab):
    columns = ("id", "op_date", "op_type", "product_name", "supplier_name", "quantity")
    headers = ("Код", "Дата", "Тип", "Товар", "Поставщик", "Кол-во")

    def __init__(self, parent):
        self.filter_type = tk.StringVar()
        super().__init__(parent)

    def load(self):
        self.tree.delete(*self.tree.get_children())
        params = {}
        if self.filter_type.get(): params["op_type"] = self.filter_type.get()
        data = safe_get(f"{API}/operations", params=params)
        if data:
            for o in data:
                self.tree.insert("", "end", values=(o["id"], o["op_date"], o["op_type"], o["product_name"], o["supplier_name"], o["quantity"]))

    def on_add(self): OperationForm(self)
    def on_edit(self):
        oid = self.get_selected_id()
        if oid: OperationForm(self, safe_get(f"{API}/operations/{oid}"))
    def on_delete(self):
        oid = self.get_selected_id()
        if oid and messagebox.askyesno("Удаление", "Удалить операцию?"):
            requests.delete(f"{API}/operations/{oid}")
            self.load()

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

class OperationForm(tk.Toplevel):
    def __init__(self, parent, data=None):
        super().__init__(parent)
        self.parent = parent; self.data = data or {}
        self.title("Добавление операции")
        self.geometry("400x300")

        products = safe_get(f"{API}/products") or []
        suppliers = safe_get(f"{API}/suppliers") or []
        self.product_map = {f"{p['name']}": p["id"] for p in products}
        self.supplier_map = {f"{s['name']}": s["id"] for s in suppliers}

        self.op_type = tk.StringVar(value=self.data.get("op_type", "приход"))
        self.product = tk.StringVar()
        self.supplier = tk.StringVar()
        self.qty = tk.StringVar(value=str(self.data.get("quantity", "")))
        self.date = tk.StringVar(value=self.data.get("op_date") or datetime.date.today().isoformat())

        # Установка текущих значений
        for name, pid in self.product_map.items():
            if pid == self.data.get("product_id"): self.product.set(name)
        for name, sid in self.supplier_map.items():
            if sid == self.data.get("supplier_id"): self.supplier.set(name)

        f = tk.Frame(self, padx=15, pady=15); f.pack(fill="both", expand=True)
        
        rows = [
            ("Тип операции*:", tk.ttk.Combobox(f, textvariable=self.op_type, values=["приход", "расход"], state="readonly")),
            ("Товар*:", tk.ttk.Combobox(f, textvariable=self.product, values=list(self.product_map.keys()), state="readonly")),
            ("Поставщик*:", tk.ttk.Combobox(f, textvariable=self.supplier, values=list(self.supplier_map.keys()), state="readonly")),
            ("Количество*:", tk.Entry(f, textvariable=self.qty)),
            ("Дата*:", tk.Entry(f, textvariable=self.date))
        ]
        
        for i, (label, widget) in enumerate(rows):
            tk.Label(f, text=label).grid(row=i, column=0, sticky="e", pady=5)
            widget.grid(row=i, column=1, padx=5, pady=5, sticky="ew")

        tk.Button(f, text="Сохранить", command=self.save).grid(row=10, column=0, pady=15)
        tk.Button(f, text="Отмена", command=self.destroy).grid(row=10, column=1)

    def save(self):
        if not self.product.get() or not self.supplier.get():
            return messagebox.showerror("Ошибка", "Выберите товар и поставщика")
        try:
            qty = int(self.qty.get())
            if qty <= 0: raise ValueError
        except ValueError:
            return messagebox.showerror("Ошибка", "Количество должно быть положительным")

        data = {
            "op_type": self.op_type.get(),
            "product_id": self.product_map[self.product.get()],
            "supplier_id": self.supplier_map[self.supplier.get()],
            "quantity": qty,
            "op_date": self.date.get()
        }
        if self.data.get("id"): requests.put(f"{API}/operations/{self.data['id']}", json=data)
        else: requests.post(f"{API}/operations", json=data)
        self.parent.load(); self.destroy()

# ---------- Отчёты (как на 4-м макете) ----------
class ReportsTab(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        
        f = tk.LabelFrame(self, text="Формирование отчётов", padx=20, pady=20)
        f.pack(padx=40, pady=40, fill="x")

        # Блок 1
        row1 = tk.Frame(f); row1.pack(fill="x", pady=10)
        tk.Label(row1, text="Тип отчёта:").pack(side="left")
        ttk.Combobox(row1, values=["Отчёт об остатках"], state="readonly", width=25).pack(side="left", padx=10)
        
        # Блок 2
        row2 = tk.Frame(f); row2.pack(fill="x", pady=10)
        tk.Label(row2, text="Период с:").pack(side="left")
        tk.Entry(row2, width=12).pack(side="left", padx=5)
        tk.Label(row2, text="по:").pack(side="left")
        tk.Entry(row2, width=12).pack(side="left")
        
        # Блок 3
        row3 = tk.Frame(f); row3.pack(fill="x", pady=10)
        tk.Label(row3, text="Поставщик:").pack(side="left")
        ttk.Combobox(row3, values=["Все"], state="readonly", width=25).pack(side="left", padx=10)

        # Кнопки
        row4 = tk.Frame(f); row4.pack(fill="x", pady=20)
        tk.Button(row4, text="Сформировать .docx", command=lambda: self._download("stock", "report.docx")).pack(side="left", padx=5)
        tk.Button(row4, text="Сформировать .xlsx", command=lambda: self._download("stock", "report.xlsx")).pack(side="left", padx=5)
        tk.Button(row4, text="Сформировать .pdf", command=lambda: self._download("inventory", "report.pdf")).pack(side="left", padx=5)

    def _download(self, endpoint, default_name):
        try:
            r = requests.get(f"{API}/reports/{endpoint}", timeout=10)
            r.raise_for_status()
            path = filedialog.asksaveasfilename(defaultextension=default_name.split(".")[-1], initialfile=default_name)
            if path:
                with open(path, "wb") as f: f.write(r.content)
                messagebox.showinfo("Готово", f"Сохранено: {path}")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

if __name__ == "__main__":
    App().mainloop()