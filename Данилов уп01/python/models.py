class Product:
    def __init__(self, id=None, name="", unit="", price=0.0, description=""):
        self.id = id
        self.name = name
        self.unit = unit
        self.price = price
        self.description = description

    def to_dict(self):
        return {"id": self.id, "name": self.name, "unit": self.unit,
                "price": float(self.price), "description": self.description or ""}

    @staticmethod
    def from_dict(d):
        return Product(d.get("id"), d.get("name",""), d.get("unit",""),
                       d.get("price",0.0), d.get("description",""))


class Supplier:
    def __init__(self, id=None, name="", address="", phone=""):
        self.id = id
        self.name = name
        self.address = address
        self.phone = phone

    def to_dict(self):
        return {"id": self.id, "name": self.name,
                "address": self.address or "", "phone": self.phone or ""}

    @staticmethod
    def from_dict(d):
        return Supplier(d.get("id"), d.get("name",""),
                        d.get("address",""), d.get("phone",""))


class Operation:
    def __init__(self, id=None, op_type="приход", product_id=None,
                 supplier_id=None, quantity=0, op_date=None, price=None):
        self.id = id
        self.op_type = op_type
        self.product_id = product_id
        self.supplier_id = supplier_id
        self.quantity = quantity
        self.op_date = op_date
        self.price = price  # <-- добавили цену

    def to_dict(self):
        return {"id": self.id, "op_type": self.op_type,
                "product_id": self.product_id, "supplier_id": self.supplier_id,
                "quantity": self.quantity, "op_date": str(self.op_date),
                "price": float(self.price) if self.price is not None else None}

    @staticmethod
    def from_dict(d):
        return Operation(d.get("id"), d.get("op_type","приход"),
                         d.get("product_id"), d.get("supplier_id"),
                         d.get("quantity",0), d.get("op_date"),
                         d.get("price"))

    @staticmethod
    def from_dict(d):
        return Operation(d.get("id"), d.get("op_type","приход"),
                         d.get("product_id"), d.get("supplier_id"),
                         d.get("quantity",0), d.get("op_date"))