"""
RUN.py — упрощенный файл запуска проекта «Учёт товаров на складе».
Запуск: python run.py
"""

import os
import sys
import subprocess

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def run_server():
    """Запускает FastAPI-сервер (API на http://127.0.0.1:8000)."""
    print("\n>>> Запуск сервера (API)... Не закрывайте это окно!")
    subprocess.run([sys.executable, "-m", "uvicorn", "server:app", "--reload"], cwd=BASE_DIR)


def run_client():
    """Запускает Tkinter-клиент (требует запущенного сервера)."""
    print("\n>>> Запуск клиента...")
    subprocess.run([sys.executable, "client.py"], cwd=BASE_DIR)


def menu():
    while True:
        print("""
========== ЗАПУСК ПРОГРАММЫ ==========
1. Запустить Сервер
2. Запустить Клиент
0. Выход
======================================
        """)
        choice = input("Выберите пункт: ").strip()
        if choice == "1":
            run_server()
        elif choice == "2":
            run_client()
        elif choice == "0":
            break
        else:
            print("Неверный пункт. Введите 0, 1 или 2.")


if __name__ == "__main__":
    menu()