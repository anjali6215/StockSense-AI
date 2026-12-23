
import uuid
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    Numeric,
    UniqueConstraint,
    Uuid,
    false,
    true
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.database.base import Base
from backend.models.mixins import UUIDMixin, TimestampMixin


class ProductSupplier(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "product_suppliers"

    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "product_id",
            "supplier_id",
            name="uq_product_suppliers_organization_product_supplier"
        ),
        ForeignKeyConstraint(
            ["organization_id", "product_id"],
            ["products.organization_id", "products.id"],
            name="fk_product_suppliers_organization_product",
            ondelete="RESTRICT"
        ),
        ForeignKeyConstraint(
            ["organization_id", "supplier_id"],
            ["suppliers.organization_id", "suppliers.id"],
            name="fk_product_suppliers_organization_supplier",
            ondelete="RESTRICT"
        ),
        CheckConstraint(
            "purchase_price >= 0",
            name="ck_product_suppliers_purchase_price_nonnegative"
        ),
        CheckConstraint(
            "lead_time_days >= 0",
            name="ck_product_suppliers_lead_time_nonnegative"
        ),
        CheckConstraint(
            "minimum_order_quantity > 0",
            name="ck_product_suppliers_minimum_quantity_positive"
        ),
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            "organizations.id",
            ondelete="RESTRICT"
        ),
        nullable=False
    )

    product_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False
    )

    supplier_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False
    )

    purchase_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False
    )

    lead_time_days: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    minimum_order_quantity: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        nullable=False
    )

    is_preferred: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=false(),
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=true(),
        nullable=False
    )
