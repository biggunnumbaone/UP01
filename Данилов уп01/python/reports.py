import os
from docx import Document
import openpyxl
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# Шрифт с кириллицей для PDF (Windows)
try:
    pdfmetrics.registerFont(TTFont('DejaVu', 'C:/Windows/Fonts/DejaVuSans.ttf'))
    PDF_FONT = 'DejaVu'
except Exception:
    PDF_FONT = 'Helvetica'


class ReportBuilder:
    def __init__(self, db):
        self.db = db

    # 1) Приходная накладная .docx
    def build_receipt_docx(self, operation_id, path):
        op = self.db.get_operation(operation_id)
        if not op:
            raise ValueError("Операция не найдена")
        product = self.db.get_product(op["product_id"])
        supplier = self.db.get_supplier(op["supplier_id"])

        doc = Document()
        doc.add_heading("Приходная накладная", level=1)
        doc.add_paragraph(f"Номер операции: {op['id']}")
        doc.add_paragraph(f"Дата: {op['op_date']}")
        doc.add_paragraph(f"Поставщик: {supplier['name']}")
        doc.add_paragraph(f"Адрес: {supplier.get('address','')}")
        doc.add_paragraph(f"Телефон: {supplier.get('phone','')}")

        table = doc.add_table(rows=2, cols=4)
        table.style = "Table Grid"
        hdr = table.rows[0].cells
        hdr[0].text, hdr[1].text = "Товар", "Количество"
        hdr[2].text, hdr[3].text = "Ед.", "Цена"
        row = table.rows[1].cells
        row[0].text = product["name"]
        row[1].text = str(op["quantity"])
        row[2].text = product["unit"]
        row[3].text = f"{float(product['price']):.2f}"

        doc.add_paragraph("")
        doc.add_paragraph("Подпись кладовщика: ____________________")
        doc.save(path)
        return path

    # 2) Отчёт об остатках .xlsx
    def build_stock_xlsx(self, path):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Остатки"
        ws.append(["Код", "Наименование", "Ед.", "Цена", "Остаток"])
        for row in self.db.get_remainders():
            ws.append([row["id"], row["name"], row["unit"],
                       float(row["price"]), row["remainder"]])
        for col, w in zip("ABCDE", [8, 30, 8, 12, 12]):
            ws.column_dimensions[col].width = w
        wb.save(path)
        return path

    # 3) Акт инвентаризации .pdf
    def build_inventory_pdf(self, path, inv_date):
        c = canvas.Canvas(path, pagesize=A4)
        width, height = A4
        y = height - 50

        c.setFont(PDF_FONT, 14)
        c.drawString(180, y, "АКТ ИНВЕНТАРИЗАЦИИ")
        y -= 25
        c.setFont(PDF_FONT, 10)
        c.drawString(50, y, f"Дата инвентаризации: {inv_date}")
        y -= 30

        c.drawString(50, y, "Наименование")
        c.drawString(320, y, "Ед.")
        c.drawString(380, y, "Остаток")
        y -= 5
        c.line(50, y, 540, y)
        y -= 15

        for row in self.db.get_remainders():
            c.drawString(50, y, str(row["name"])[:45])
            c.drawString(320, y, str(row["unit"]))
            c.drawString(380, y, str(row["remainder"]))
            y -= 15
            if y < 60:
                c.showPage()
                y = height - 50
                c.setFont(PDF_FONT, 10)

        y -= 30
        c.drawString(50, y, "Ответственное лицо: ____________________")
        c.save()
        return path