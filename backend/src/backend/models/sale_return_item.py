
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
    Uuid,
    func,
)
from sqlalchemy import Enum as SQLAlchemyEnum
from sqlalchemy.orm import Mapped, mapped_column

from backend.database.base import Base
from backend.models.mixins import UUIDMixin
from backend.models.enums import ReturnItemCondition


class SaleReturnItem(UUIDMixin, Base):
    __tablename__ = "sale_return_items"

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "sale_return_id"],
            [
                "sale_returns.organization_id",
                "sale_returns.id",
            ],
            name="fk_sale_return_items_organization_return",
            ondelete="RESTRICT",
        ),

        ForeignKeyConstraint(
            ["organization_id", "sale_item_id"],
            [
                "sale_items.organization_id",
                "sale_items.id",
            ],
            name="fk_sale_return_items_organization_sale_item",
            ondelete="RESTRICT",
        ),

        CheckConstraint(
            "quantity > 0",
            name="ck_sale_return_items_quantity_positive",
        ),

        CheckConstraint(
            "refund_amount >= 0",
            name="ck_sale_return_items_refund_nonnegative",
        ),

        CheckConstraint(
            "restock_quantity >= 0",
            name="ck_sale_return_items_restock_nonnegative",
        ),

        CheckConstraint(
            "restock_quantity <= quantity",
            name="ck_sale_return_items_restock_valid",
        ),

        CheckConstraint(
            """
            condition = 'RESALABLE'
            OR restock_quantity = 0
            """,
            name="ck_sale_return_items_restock_condition",
        ),

        Index(
            "ix_sale_return_items_org_return",
            "organization_id",
            "sale_return_id",
        ),

        Index(
            "ix_sale_return_items_org_sale_item",
            "organization_id",
            "sale_item_id",
        ),
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
    )

    sale_return_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    sale_item_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    quantity: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        nullable=False,
    )

    refund_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    condition: Mapped[ReturnItemCondition] = mapped_column(
        SQLAlchemyEnum(
            ReturnItemCondition,
            name="return_item_condition",
            validate_strings=True,
        ),
        nullable=False,
    )

    restock_quantity: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        default=Decimal("0.000"),
        server_default="0",
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
