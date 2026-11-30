import openpyxl
from db import Database

def import_pricelist(path):
    """
    Ожидаемый формат .xlsx:
    | Наименование | Ед. | Цена | Описание |
    """
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb.active
    db = Database(); db.connect()

    added, errors = 0, []
    for i, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        try:
            name, unit, price, desc = row[0], row[1], row[2], row[3]
            if not name or not unit or price is None:
                raise ValueError("пустые обязательные поля")
            db.insert_product({
                "name": str(name),
                "unit": str(unit),
                "price": float(price),
                "description": str(desc) if desc else ""
            })
            added += 1
        except Exception as e:
            errors.append(f"Строка {i}: {e}")

    db.close()
    return {"added": added, "errors": errors}

if __name__ == "__main__":
    import sys
    result = import_pricelist(sys.argv[1])
    print(f"Добавлено: {result['added']}")
    for err in result["errors"]:
        print("Ошибка:", err)