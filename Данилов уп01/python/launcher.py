import tkinter as tk
from tkinter import ttk, messagebox
import subprocess
import sys
import os

def run_server():
    """Запускает сервер в отдельном окне консоли"""
    try:
        # Запускаем server.py через uvicorn в новом окне
        subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "server:app", "--reload"],
            creationflags=subprocess.CREATE_NEW_CONSOLE,
            cwd=os.path.dirname(os.path.abspath(__file__))
        )
    except Exception as e:
        messagebox.showerror("Ошибка", f"Не удалось запустить сервер:\n{e}")

def run_client():
    """Запускает клиент в отдельном окне консоли"""
    try:
        subprocess.Popen(
            [sys.executable, "client.py"],
            creationflags=subprocess.CREATE_NEW_CONSOLE,
            cwd=os.path.dirname(os.path.abspath(__file__))
        )
    except Exception as e:
        messagebox.showerror("Ошибка", f"Не удалось запустить клиент:\n{e}")

def run_import():
    """Запускает импорт прайс-листа"""
    # Спрашиваем путь к файлу
    from tkinter import filedialog
    path = filedialog.askopenfilename(title="Выберите файл прайс-листа", filetypes=[("Excel files", "*.xlsx")])
    if path:
        try:
            subprocess.Popen(
                [sys.executable, "import_pricelist.py", path],
                creationflags=subprocess.CREATE_NEW_CONSOLE,
                cwd=os.path.dirname(os.path.abspath(__file__))
            )
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось запустить импорт:\n{e}")

# --- Создаем главное окно ---
root = tk.Tk()
root.title("Запуск приложения «Учёт товаров на складе»")
root.geometry("400x300")
root.resizable(False, False)

# Применяем стили
style = ttk.Style()
style.configure("TButton", font=("Arial", 12), padding=10)

# Заголовок
tk.Label(root, text="Панель управления", font=("Arial", 16, "bold")).pack(pady=20)

# Кнопки
btn_server = ttk.Button(root, text="▶ Запустить Сервер", command=run_server)
btn_server.pack(fill="x", padx=40, pady=5)

btn_client = ttk.Button(root, text="💻 Запустить Клиент", command=run_client)
btn_client.pack(fill="x", padx=40, pady=5)

btn_import = ttk.Button(root, text="📥 Импорт из Excel (.xlsx)", command=run_import)
btn_import.pack(fill="x", padx=40, pady=5)

# Подсказка внизу
tk.Label(root, text="* Сервер должен быть запущен до клиента", font=("Arial", 9, "italic"), fg="gray").pack(side="bottom", pady=10)

root.mainloop()