from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional
import os, tempfile, datetime

from db import Database
from reports import ReportBuilder

app = FastAPI(title="Warehouse API")
db = Database()
db.connect()
reports = ReportBuilder(db)

# ---------- Схемы ----------
class ProductIn(BaseModel):
    name: str
    unit: str
    price: float
    description: Optional[str] = ""

class SupplierIn(BaseModel):
    name: str
    address: Optional[str] = ""
    phone: Optional[str] = ""

class OperationIn(BaseModel):
    op_type: str
    product_id: int
    supplier_id: Optional[int] = None
    quantity: int
    op_date: str
    price: Optional[float] = None

# ---------- Товары ----------
@app.get("/products")
def list_products(search: str = ""):
    return db.get_products(search)

@app.get("/products/{pid}")
def get_product(pid: int):
    p = db.get_product(pid)
    if not p: raise HTTPException(404, "Не найдено")
    return p

@app.post("/products")
def create_product(p: ProductIn):
    return {"id": db.insert_product(p.dict())}

@app.put("/products/{pid}")
def update_product(pid: int, p: ProductIn):
    db.update_product(pid, p.dict()); return {"ok": True}

@app.delete("/products/{pid}")
def delete_product(pid: int):
    db.delete_product(pid); return {"ok": True}

# ---------- Поставщики ----------
@app.get("/suppliers")
def list_suppliers(search: str = ""):
    return db.get_suppliers(search)

@app.get("/suppliers/{sid}")
def get_supplier(sid: int):
    s = db.get_supplier(sid)
    if not s: raise HTTPException(404, "Не найдено")
    return s

@app.post("/suppliers")
def create_supplier(s: SupplierIn):
    return {"id": db.insert_supplier(s.dict())}

@app.put("/suppliers/{sid}")
def update_supplier(sid: int, s: SupplierIn):
    db.update_supplier(sid, s.dict()); return {"ok": True}

@app.delete("/suppliers/{sid}")
def delete_supplier(sid: int):
    db.delete_supplier(sid); return {"ok": True}

# ---------- Операции ----------
@app.get("/operations")
def list_operations(op_type: Optional[str] = None,
                    supplier_id: Optional[int] = None,
                    date_from: Optional[str] = None,
                    date_to: Optional[str] = None):
    return db.get_operations(op_type, supplier_id, date_from, date_to)

@app.get("/operations/archive")
def list_archive():
    return db.get_archived_operations()

@app.get("/operations/{oid}")
def get_operation(oid: int):
    o = db.get_operation(oid)
    if not o: raise HTTPException(404, "Не найдено")
    return o

@app.post("/operations")
def create_operation(o: OperationIn):
    try:
        return {"id": db.insert_operation(o.dict())}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.put("/operations/{oid}")
def update_operation(oid: int, o: OperationIn):
    db.update_operation(oid, o.dict()); return {"ok": True}

@app.delete("/operations/{oid}")
def delete_operation(oid: int):
    db.delete_operation(oid); return {"ok": True}

@app.post("/operations/{oid}/archive")
def archive_operation(oid: int):
    try:
        db.archive_operation(oid)
        return {"ok": True}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/operations/archive/{oid}/restore")
def restore_operation(oid: int):
    try:
        new_id = db.unarchive_operation(oid)
        return {"ok": True, "new_id": new_id}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# ---------- Остатки ----------
@app.get("/remainders")
def remainders():
    return db.get_remainders()

# ---------- Отчёты ----------
@app.get("/reports/receipt/{operation_id}")
def report_receipt(operation_id: int):
    path = os.path.join(tempfile.gettempdir(), f"receipt_{operation_id}.docx")
    reports.build_receipt_docx(operation_id, path)
    return FileResponse(path, filename=f"receipt_{operation_id}.docx")

@app.get("/reports/stock")
def report_stock():
    path = os.path.join(tempfile.gettempdir(), "stock.xlsx")
    reports.build_stock_xlsx(path)
    return FileResponse(path, filename="stock.xlsx")

@app.get("/reports/inventory")
def report_inventory():
    path = os.path.join(tempfile.gettempdir(), "inventory.pdf")
    reports.build_inventory_pdf(path, datetime.date.today().isoformat())
    return FileResponse(path, filename="inventory.pdf")