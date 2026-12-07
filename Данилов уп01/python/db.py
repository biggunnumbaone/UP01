import psycopg
from psycopg.rows import dict_row

DB_CONFIG = {
    "host": "10.115.0.125",
    "port": 5433,
    "dbname": "UP01_user03",
    "user": "postgres",
    "password": "1234",
    "client_encoding": "UTF8"
}

class Database:
    def __init__(self, config=DB_CONFIG):
        self.config = config
        self.conn = None

    def connect(self):
        self.conn = psycopg.connect(**self.config)

    def close(self):
        if self.conn:
            self.conn.close()

    def _cursor(self):
        return self.conn.cursor(row_factory=dict_row)

    # ---------- Товары ----------
    def get_products(self, search=""):
        with self._cursor() as cur:
            if search:
                cur.execute("SELECT * FROM Product WHERE name ILIKE %s ORDER BY id", (f"%{search}%",))
            else:
                cur.execute("SELECT * FROM Product ORDER BY id")
            return [dict(r) for r in cur.fetchall()]

    def get_product(self, pid):
        with self._cursor() as cur:
            cur.execute("SELECT * FROM Product WHERE id=%s", (pid,))
            r = cur.fetchone()
            return dict(r) if r else None

    def insert_product(self, data: dict):
        with self._cursor() as cur:
            cur.execute(
                "INSERT INTO Product (name, unit, price, description) VALUES (%s,%s,%s,%s) RETURNING id",
                (data["name"], data["unit"], data["price"], data.get("description",""))
            )
            new_id = cur.fetchone()["id"]
            self.conn.commit()
            return new_id

    def update_product(self, pid, data: dict):
        with self._cursor() as cur:
            cur.execute(
                "UPDATE Product SET name=%s, unit=%s, price=%s, description=%s WHERE id=%s",
                (data["name"], data["unit"], data["price"], data.get("description",""), pid)
            )
            self.conn.commit()

    def delete_product(self, pid):
        with self._cursor() as cur:
            cur.execute("DELETE FROM Product WHERE id=%s", (pid,))
            self.conn.commit()

    # ---------- Поставщики ----------
    def get_suppliers(self, search=""):
        with self._cursor() as cur:
            if search:
                cur.execute("SELECT * FROM Supplier WHERE name ILIKE %s ORDER BY id", (f"%{search}%",))
            else:
                cur.execute("SELECT * FROM Supplier ORDER BY id")
            return [dict(r) for r in cur.fetchall()]

    def get_supplier(self, sid):
        with self._cursor() as cur:
            cur.execute("SELECT * FROM Supplier WHERE id=%s", (sid,))
            r = cur.fetchone()
            return dict(r) if r else None

    def insert_supplier(self, data: dict):
        with self._cursor() as cur:
            cur.execute(
                "INSERT INTO Supplier (name, address, phone) VALUES (%s,%s,%s) RETURNING id",
                (data["name"], data.get("address",""), data.get("phone",""))
            )
            new_id = cur.fetchone()["id"]
            self.conn.commit()
            return new_id

    def update_supplier(self, sid, data: dict):
        with self._cursor() as cur:
            cur.execute(
                "UPDATE Supplier SET name=%s, address=%s, phone=%s WHERE id=%s",
                (data["name"], data.get("address",""), data.get("phone",""), sid)
            )
            self.conn.commit()

    def delete_supplier(self, sid):
        with self._cursor() as cur:
            cur.execute("DELETE FROM Supplier WHERE id=%s", (sid,))
            self.conn.commit()

    # ---------- Операции ----------
    def get_operations(self, op_type=None, supplier_id=None, date_from=None, date_to=None):
        q = """
            SELECT o.id, o.op_date, o.op_type, o.price,
                   p.name AS product_name, 
                   s.name AS supplier_name, 
                   o.quantity 
            FROM Operation o
            JOIN Product p ON o.product_id = p.id
            LEFT JOIN Supplier s ON o.supplier_id = s.id
            WHERE 1=1
        """
        params = []
        if op_type:
            q += " AND o.op_type=%s"
            params.append(op_type)
        if supplier_id:
            q += " AND o.supplier_id=%s"
            params.append(supplier_id)
        if date_from:
            q += " AND o.op_date>=%s"
            params.append(date_from)
        if date_to:
            q += " AND o.op_date<=%s"
            params.append(date_to)
        
        q += " ORDER BY o.op_date, o.id"
        
        with self._cursor() as cur:
            cur.execute(q, params)
            return [dict(r) for r in cur.fetchall()]

    def get_operation(self, oid):
        with self._cursor() as cur:
            cur.execute("SELECT * FROM Operation WHERE id=%s", (oid,))
            r = cur.fetchone()
            return dict(r) if r else None

    def insert_operation(self, data: dict):
        with self._cursor() as cur:
            # Проверка остатков для РАСХОДА
            if data["op_type"] == "расход":
                cur.execute("""
                    SELECT 
                        COALESCE((SELECT SUM(quantity) FROM Operation WHERE product_id=%s AND op_type='приход'), 0) +
                        COALESCE((SELECT SUM(quantity) FROM Operation_Archive WHERE product_id=%s AND op_type='приход'), 0) -
                        COALESCE((SELECT SUM(quantity) FROM Operation WHERE product_id=%s AND op_type='расход'), 0) -
                        COALESCE((SELECT SUM(quantity) FROM Operation_Archive WHERE product_id=%s AND op_type='расход'), 0) AS rem
                """, (data["product_id"], data["product_id"], data["product_id"], data["product_id"]))
                
                current_remainder = cur.fetchone()["rem"]
                if data["quantity"] > current_remainder:
                    raise ValueError(f"Недостаточно товара! На складе осталось: {current_remainder}")

            # Вставка с ценой
            cur.execute(
                "INSERT INTO Operation (op_type, product_id, supplier_id, quantity, op_date, price) "
                "VALUES (%s,%s,%s,%s,%s,%s) RETURNING id",
                (data["op_type"], data["product_id"], data.get("supplier_id"), 
                 data["quantity"], data["op_date"], data.get("price"))
            )
            new_id = cur.fetchone()["id"]
            self.conn.commit()
            return new_id

    def update_operation(self, oid, data: dict):
        with self._cursor() as cur:
            # Проверка остатков при изменении РАСХОДА (исключая текущую операцию)
            if data["op_type"] == "расход":
                cur.execute("""
                    SELECT 
                        COALESCE((SELECT SUM(quantity) FROM Operation WHERE product_id=%s AND op_type='приход'), 0) +
                        COALESCE((SELECT SUM(quantity) FROM Operation_Archive WHERE product_id=%s AND op_type='приход'), 0) -
                        COALESCE((SELECT SUM(quantity) FROM Operation WHERE product_id=%s AND op_type='расход' AND id != %s), 0) -
                        COALESCE((SELECT SUM(quantity) FROM Operation_Archive WHERE product_id=%s AND op_type='расход'), 0) AS rem
                """, (data["product_id"], data["product_id"], data["product_id"], oid, data["product_id"]))
                
                current_remainder = cur.fetchone()["rem"]
                if data["quantity"] > current_remainder:
                    raise ValueError(f"Недостаточно товара! С учетом изменений на складе останется: {current_remainder - data['quantity']}")

            # Обновление (включая цену!)
            cur.execute(
                "UPDATE Operation SET op_type=%s, product_id=%s, supplier_id=%s, "
                "quantity=%s, op_date=%s, price=%s WHERE id=%s",
                (data["op_type"], data["product_id"], data.get("supplier_id"),
                 data["quantity"], data["op_date"], data.get("price"), oid)
            )
            self.conn.commit()

    def delete_operation(self, oid):
        with self._cursor() as cur:
            cur.execute("DELETE FROM Operation WHERE id=%s", (oid,))
            self.conn.commit()

    # ---------- Архивация ----------
    def get_archived_operations(self):
        q = """
            SELECT a.id, a.op_date, a.op_type, a.archived_date, a.price,
                   p.name AS product_name, s.name AS supplier_name, a.quantity 
            FROM Operation_Archive a
            JOIN Product p ON a.product_id = p.id
            LEFT JOIN Supplier s ON a.supplier_id = s.id
            ORDER BY a.op_date DESC
        """
        with self._cursor() as cur:
            cur.execute(q)
            return [dict(r) for r in cur.fetchall()]

    def archive_operation(self, oid):
        with self._cursor() as cur:
            cur.execute("SELECT op_type, product_id, supplier_id, quantity, op_date, price FROM Operation WHERE id=%s", (oid,))
            row = cur.fetchone()
            if not row:
                raise ValueError("Операция не найдена")
            
            cur.execute(
                "INSERT INTO Operation_Archive (op_type, product_id, supplier_id, quantity, op_date, price) "
                "VALUES (%s,%s,%s,%s,%s,%s)",
                (row["op_type"], row["product_id"], row["supplier_id"], 
                 row["quantity"], row["op_date"], row["price"])
            )
            
            cur.execute("DELETE FROM Operation WHERE id=%s", (oid,))
            self.conn.commit()

    def unarchive_operation(self, oid):
        with self._cursor() as cur:
            cur.execute("SELECT op_type, product_id, supplier_id, quantity, op_date, price FROM Operation_Archive WHERE id=%s", (oid,))
            row = cur.fetchone()
            if not row:
                raise ValueError("Запись в архиве не найдена")
            
            cur.execute(
                "INSERT INTO Operation (op_type, product_id, supplier_id, quantity, op_date, price) "
                "VALUES (%s,%s,%s,%s,%s,%s) RETURNING id",
                (row["op_type"], row["product_id"], row["supplier_id"], 
                 row["quantity"], row["op_date"], row["price"])
            )
            new_id = cur.fetchone()["id"]
            
            cur.execute("DELETE FROM Operation_Archive WHERE id=%s", (oid,))
            self.conn.commit()
            return new_id

    # ---------- Остатки ----------
    def get_remainders(self):
        with self._cursor() as cur:
            cur.execute("""
                SELECT p.id, p.name, p.unit, p.price,
                       COALESCE((SELECT SUM(quantity) FROM Operation WHERE product_id=p.id AND op_type='приход'), 0) +
                       COALESCE((SELECT SUM(quantity) FROM Operation_Archive WHERE product_id=p.id AND op_type='приход'), 0) -
                       COALESCE((SELECT SUM(quantity) FROM Operation WHERE product_id=p.id AND op_type='расход'), 0) -
                       COALESCE((SELECT SUM(quantity) FROM Operation_Archive WHERE product_id=p.id AND op_type='расход'), 0) AS remainder
                FROM Product p
                ORDER BY p.name
            """)
            return [dict(r) for r in cur.fetchall()]