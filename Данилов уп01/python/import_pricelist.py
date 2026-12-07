import sys
import datetime
import openpyxl
from db import Database

def import_pricelist(path):
    """
    Ожидаемый формат .xlsx:
    | Наименование | Ед. | Цена | Описание |
    """
    try:
        wb = openpyxl.load_workbook(path, data_only=True)
        ws = wb.active
    except Exception as e:
        return {"added": 0, "errors": [f"Не удалось открыть файл: {e}"]}

    db = Database()
    db.connect()

    added, errors = 0, []
    
    # Проверяем, что в файле есть хотя бы 2 строки (заголовок и данные)
    if ws.max_row < 2:
        return {"added": 0, "errors": ["Файл пустой или содержит только заголовки"]}

    for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        try:
            # Безопасно извлекаем данные (на случай, если в строке меньше 4 колонок)
            name = row[0] if len(row) > 0 else None
            unit = row[1] if len(row) > 1 else None
            price = row[2] if len(row) > 2 else None
            desc = row[3] if len(row) > 3 else ""

            if not name or not unit or price is None:
                raise ValueError("пустые обязательные поля")

            # Если Excel превратил цену в дату - пропускаем с ошибкой
            if isinstance(price, (datetime.datetime, datetime.date)):
                raise ValueError("цена распознана как дата (проверьте формат ячеек в Excel)")

            # Пробуем преобразовать цену в число (на случай, если там текст)
            try:
                price_float = float(price)
            except (ValueError, TypeError):
                raise ValueError(f"некорректная цена: '{price}'")

            db.insert_product({
                "name": str(name).strip(),
                "unit": str(unit).strip(),
                "price": price_float,
                "description": str(desc).strip() if desc else ""
            })
            added += 1
        except Exception as e:
            errors.append(f"Строка {i}: {e}")

    db.close()
    return {"added": added, "errors": errors}

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Ошибка: укажите путь к файлу .xlsx")
        print("Пример: python import_pricelist.py pricelist.xlsx")
    else:
        result = import_pricelist(sys.argv[1])
        print(f"Добавлено: {result['added']}")
        for err in result["errors"]:
            print("Ошибка:", err)