
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.database.base import Base
from backend.models.mixins import UUIDMixin


class SaleItem(UUIDMixin, Base):
    __tablename__ = "sale_items"

    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_sale_items_organization_id",
        ),

        ForeignKeyConstraint(
            ["organization_id", "sale_id"],
            ["sales.organization_id", "sales.id"],
            name="fk_sale_items_organization_sale",
            ondelete="RESTRICT",
        ),

        ForeignKeyConstraint(
            ["organization_id", "product_id"],
            ["products.organization_id", "products.id"],
            name="fk_sale_items_organization_product",
            ondelete="RESTRICT",
        ),

        ForeignKeyConstraint(
            ["organization_id", "inventory_batch_id"],
            [
                "inventory_batches.organization_id",
                "inventory_batches.id",
            ],
            name="fk_sale_items_organization_batch",
            ondelete="RESTRICT",
        ),

        CheckConstraint(
            "quantity > 0",
            name="ck_sale_items_quantity_positive",
        ),

        CheckConstraint(
            "unit_price >= 0",
            name="ck_sale_items_unit_price_nonnegative",
        ),

        CheckConstraint(
            "unit_cost >= 0",
            name="ck_sale_items_unit_cost_nonnegative",
        ),

        CheckConstraint(
            "discount_amount >= 0",
            name="ck_sale_items_discount_nonnegative",
        ),

        CheckConstraint(
            "tax_amount >= 0",
            name="ck_sale_items_tax_nonnegative",
        ),

        CheckConstraint(
            "line_total >= 0",
            name="ck_sale_items_line_total_nonnegative",
        ),

        CheckConstraint(
            "discount_amount <= ROUND(quantity * unit_price, 2)",
            name="ck_sale_items_discount_valid",
        ),

        CheckConstraint(
            """
            line_total =
                ROUND(quantity * unit_price, 2)
                - discount_amount
                + tax_amount
            """,
            name="ck_sale_items_total_calculation",
        ),

        Index(
            "ix_sale_items_org_sale",
            "organization_id",
            "sale_id",
        ),

        Index(
            "ix_sale_items_org_product",
            "organization_id",
            "product_id",
        ),

        Index(
            "ix_sale_items_org_batch",
            "organization_id",
            "inventory_batch_id",
        ),
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
    )

    sale_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    product_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    inventory_batch_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    quantity: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        nullable=False,
    )

    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    unit_cost: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    discount_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal("0.00"),
        server_default="0",
        nullable=False,
    )

    tax_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal("0.00"),
        server_default="0",
        nullable=False,
    )

    line_total: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
