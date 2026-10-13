from models import db
from models.supplier import Supplier
from errors import NotFoundError, ValidationError


class SupplierService:
    @staticmethod
    def list_suppliers(include_inactive: bool = False) -> list[dict]:
        query = Supplier.query
        if not include_inactive:
            query = query.filter(Supplier.is_active == True)
        suppliers = query.order_by(Supplier.name.asc()).all()
        return [s.to_dict() for s in suppliers]

    @staticmethod
    def get_supplier(supplier_id: int) -> dict:
        supplier = Supplier.query.get(supplier_id)
        if not supplier:
            raise NotFoundError("Supplier not found")
        return supplier.to_dict()

    @staticmethod
    def create_supplier(data: dict) -> Supplier:
        name = (data.get("name") or "").strip()
        if not name:
            raise ValidationError("Supplier name is required")

        supplier = Supplier(
            name=name,
            contact=data.get("contact"),
            email=data.get("email"),
            address=data.get("address"),
            lead_time_days=int(data.get("lead_time_days", 5)),
            is_active=bool(data.get("is_active", True))
        )
        db.session.add(supplier)
        db.session.commit()
        return supplier

    @staticmethod
    def update_supplier(supplier_id: int, data: dict) -> Supplier:
        supplier = Supplier.query.get(supplier_id)
        if not supplier:
            raise NotFoundError("Supplier not found")

        if "name" in data and data["name"]:
            supplier.name = data["name"].strip()
        if "contact" in data:
            supplier.contact = data["contact"]
        if "email" in data:
            supplier.email = data["email"]
        if "address" in data:
            supplier.address = data["address"]
        if "lead_time_days" in data and data["lead_time_days"] is not None:
            supplier.lead_time_days = int(data["lead_time_days"])
        if "is_active" in data and data["is_active"] is not None:
            supplier.is_active = bool(data["is_active"])

        db.session.commit()
        return supplier

    @staticmethod
    def delete_supplier(supplier_id: int) -> None:
        supplier = Supplier.query.get(supplier_id)
        if not supplier:
            raise NotFoundError("Supplier not found")
        supplier.is_active = False
        db.session.commit()
