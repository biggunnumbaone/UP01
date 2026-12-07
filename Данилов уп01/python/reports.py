import os
import datetime
from docx import Document
from docx.shared import Pt
import openpyxl
from openpyxl.styles import Font, Alignment, Border, Side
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
        
        # --- Шапка документа ---
        p_org = doc.add_paragraph()
        p_org.alignment = 2 # WD_ALIGN_PARAGRAPH.RIGHT
        run_org = p_org.add_run("Организация: ООО «Склад-Сервис»\n")
        run_org.bold = True
        p_org.add_run("ИНН: 7701234567\n")
        p_org.add_run("Адрес: г. Москва, ул. Складская, д. 1")
        
        # Заголовок по центру
        title = doc.add_paragraph()
        title.alignment = 1 # WD_ALIGN_PARAGRAPH.CENTER
        run_title = title.add_run(f"\nПРИХОДНАЯ НАКЛАДНАЯ № {op['id']}\n")
        run_title.bold = True
        run_title.font.size = Pt(16)
        
        date_p = doc.add_paragraph()
        date_p.alignment = 1
        date_p.add_run(f"от {op['op_date']} г.\n")

        # --- Информация о поставщике ---
        doc.add_paragraph(f"Поставщик: {supplier['name']}")
        doc.add_paragraph(f"Адрес: {supplier.get('address', '')}")
        doc.add_paragraph(f"Телефон: {supplier.get('phone', '')}")
        
        doc.add_paragraph("") # Пустая строка

        # --- Таблица с товарами ---
        table = doc.add_table(rows=1, cols=6)
        table.style = 'Table Grid'
        hdr_cells = table.rows[0].cells
        headers = ["№", "Наименование", "Ед. изм.", "Цена", "Кол-во", "Сумма"]
        for i, header in enumerate(headers):
            hdr_cells[i].text = header
            for paragraph in hdr_cells[i].paragraphs:
                for run in paragraph.runs:
                    run.bold = True

        # Заполняем строку с данными
        row_cells = table.add_row().cells
        qty = float(op['quantity'])
        price = float(product['price'])
        total_sum = qty * price
        
        row_cells[0].text = "1"
        row_cells[1].text = product['name']
        row_cells[2].text = product['unit']
        row_cells[3].text = f"{price:.2f}"
        row_cells[4].text = str(int(qty))
        row_cells[5].text = f"{total_sum:.2f}"

        # --- Итоговая строка ---
        doc.add_paragraph("")
        total_p = doc.add_paragraph()
        total_p.alignment = 2 # По правому краю
        run_total = total_p.add_run(f"Итого: {total_sum:.2f} руб.")
        run_total.bold = True

        doc.add_paragraph(f"\nВсего наименований: 1, на сумму {total_sum:.2f} руб.")
        doc.add_paragraph("") # Отступ

        # --- Подписи ---
        doc.add_paragraph("Отпустил (Поставщик): __________________ / _______________ /")
        doc.add_paragraph("\nПринял (Кладовщик): __________________ / _______________ /")

        doc.save(path)
        return path

    # 2) Отчёт об остатках .xlsx
    def build_stock_xlsx(self, path):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Остатки"

        # --- НАСТРОЙКА СТИЛЕЙ ---
        font_title = Font(name='Arial', size=14, bold=True)
        font_subtitle = Font(name='Arial', size=11)
        font_header = Font(name='Arial', size=10, bold=True)
        font_normal = Font(name='Arial', size=10)
        
        align_center = Alignment(horizontal='center', vertical='center')
        align_left = Alignment(horizontal='left', vertical='center')
        align_right = Alignment(horizontal='right', vertical='center')
        
        thin_border = Border(left=Side(style='thin'), right=Side(style='thin'), 
                             top=Side(style='thin'), bottom=Side(style='thin'))

        # --- ШАПКА ДОКУМЕНТА ---
        ws.merge_cells('A1:E1')
        ws['A1'] = 'ООО "Склад-Сервис"'
        ws['A1'].font = font_subtitle
        ws['A1'].alignment = align_left

        ws.merge_cells('A2:E2')
        ws['A2'] = f"Отчет об остатках товаров на {datetime.date.today().strftime('%d.%m.%Y')} г."
        ws['A2'].font = font_title
        ws['A2'].alignment = align_center

        # --- ЗАГОЛОВКИ ТАБЛИЦЫ (с 4-й строки) ---
        headers = ["Код", "Наименование", "Ед.", "Цена", "Остаток"]
        for col, text in enumerate(headers, 1):
            cell = ws.cell(row=4, column=col, value=text)
            cell.font = font_header
            cell.alignment = align_center
            cell.border = thin_border

        # --- ДАННЫЕ ---
        remainders = self.db.get_remainders()
        row_num = 5
        total_sum = 0

        for r in remainders:
            ws.cell(row=row_num, column=1, value=r["id"]).alignment = align_center
            ws.cell(row=row_num, column=2, value=r["name"]).alignment = align_left
            ws.cell(row=row_num, column=3, value=r["unit"]).alignment = align_center
            
            price_cell = ws.cell(row=row_num, column=4, value=float(r["price"]))
            price_cell.number_format = '#,##0.00'
            price_cell.alignment = align_right
            
            rem_cell = ws.cell(row=row_num, column=5, value=r["remainder"])
            rem_cell.alignment = align_right
            
            total_sum += float(r["price"]) * r["remainder"]

            for col in range(1, 6):
                ws.cell(row=row_num, column=col).font = font_normal
                ws.cell(row=row_num, column=col).border = thin_border
            
            row_num += 1

        # --- ИТОГОВАЯ СТРОКА ---
        ws.merge_cells(start_row=row_num, start_column=1, end_row=row_num, end_column=4)
        total_label = ws.cell(row=row_num, column=1, value="Итого общая стоимость:")
        total_label.font = font_header
        total_label.alignment = align_right
        total_label.border = thin_border

        total_cell = ws.cell(row=row_num, column=5, value=total_sum)
        total_cell.font = font_header
        total_cell.number_format = '#,##0.00'
        total_cell.alignment = align_right
        total_cell.border = thin_border

        # --- АВТОШИРИНА КОЛОНОК ---
        ws.column_dimensions['A'].width = 8
        ws.column_dimensions['B'].width = 35
        ws.column_dimensions['C'].width = 10
        ws.column_dimensions['D'].width = 12
        ws.column_dimensions['E'].width = 12

        wb.save(path)
        return path

    # 3) Акт инвентаризации .pdf (по ГОСТ)
    def build_inventory_pdf(self, path, inv_date):
        font_path = os.path.join(os.path.dirname(__file__), 'Arial.ttf')
        if not os.path.exists(font_path):
            font_path = "C:/Windows/Fonts/Arial.ttf"
            
        try:
            pdfmetrics.registerFont(TTFont('ArialCustom', font_path))
            font_name = 'ArialCustom'
        except Exception:
            font_name = 'Helvetica'

        c = canvas.Canvas(path, pagesize=A4)
        width, height = A4
        y = height - 50

        # --- ШАПКА ---
        c.setFont(font_name, 12)
        c.drawCentredString(width/2, y, "ООО «Склад-Сервис»")
        y -= 15
        c.drawCentredString(width/2, y, "ИНН: 7701234567")
        y -= 30
        
        c.setFont(font_name, 14)
        c.drawCentredString(width/2, y, f"АКТ ИНВЕНТАРИЗАЦИИ № {int(datetime.datetime.now().timestamp()) % 1000}")
        y -= 20
        c.setFont(font_name, 10)
        c.drawCentredString(width/2, y, f"от {inv_date} г.")
        y -= 30

        c.drawString(50, y, "Место проведения инвентаризации: склад")
        y -= 30

        # --- ТАБЛИЦА ---
        c.setFont(font_name, 10)
        c.drawString(50, y, "№")
        c.drawString(80, y, "Наименование")
        c.drawString(350, y, "Ед. изм.")
        c.drawString(420, y, "Цена")
        c.drawString(480, y, "Остаток")
        y -= 5
        c.line(50, y, 540, y)
        y -= 15

        remainders = self.db.get_remainders()
        for i, row in enumerate(remainders, 1):
            c.drawString(50, y, str(i))
            c.drawString(80, y, str(row["name"]))
            c.drawString(350, y, str(row["unit"]))
            c.drawString(420, y, f"{float(row['price']):.2f}")
            c.drawString(480, y, str(row["remainder"]))
            y -= 15
            
            if y < 100:
                c.showPage()
                c.setFont(font_name, 10)
                y = height - 50

        # --- ПОДВАЛ ---
        y -= 20
        c.line(50, y, 540, y)
        y -= 40

        c.drawString(50, y, "Председатель комиссии:")
        c.drawString(220, y, "___________________ / _________________ /")
        y -= 30
        c.drawString(50, y, "Члены комиссии:")
        c.drawString(220, y, "___________________ / _________________ /")
        y -= 20
        c.drawString(220, y, "___________________ / _________________ /")
        
        y -= 40
        c.setFont(font_name, 9)
        c.drawString(50, y, "Материальные ценности пересчитаны и внесены в опись.")
        
        c.save()
        return path