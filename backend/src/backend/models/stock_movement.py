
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
    String,
    Text,
    Uuid,
    func,
)
from sqlalchemy import Enum as SQLAlchemyEnum
from sqlalchemy.orm import Mapped, mapped_column

from backend.database.base import Base
from backend.models.mixins import UUIDMixin
from backend.models.enums import StockMovementType


class StockMovement(UUIDMixin, Base):
    __tablename__ = "stock_movements"

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "inventory_batch_id"],
            [
                "inventory_batches.organization_id",
                "inventory_batches.id",
            ],
            name="fk_stock_movements_organization_batch",
            ondelete="RESTRICT",
        ),

        ForeignKeyConstraint(
            ["organization_id", "performed_by"],
            ["users.organization_id", "users.id"],
            name="fk_stock_movements_organization_user",
            ondelete="RESTRICT",
        ),

        CheckConstraint(
            "quantity > 0",
            name="ck_stock_movements_quantity_positive",
        ),

        CheckConstraint(
            "quantity_before >= 0",
            name="ck_stock_movements_before_nonnegative",
        ),

        CheckConstraint(
            "quantity_after >= 0",
            name="ck_stock_movements_after_nonnegative",
        ),

        CheckConstraint(
            """
            (
                movement_type IN (
                    'PURCHASE',
                    'TRANSFER_IN',
                    'CUSTOMER_RETURN',
                    'ADJUSTMENT_IN'
                )
                AND quantity_after = quantity_before + quantity
            )
            OR
            (
                movement_type IN (
                    'SALE',
                    'TRANSFER_OUT',
                    'SUPPLIER_RETURN',
                    'WASTAGE',
                    'ADJUSTMENT_OUT'
                )
                AND quantity_after = quantity_before - quantity
            )
            """,
            name="ck_stock_movements_valid_quantity_change",
        ),

        Index(
            "ix_stock_movements_org_batch_created",
            "organization_id",
            "inventory_batch_id",
            "created_at",
        ),

        Index(
            "ix_stock_movements_org_reference",
            "organization_id",
            "reference_type",
            "reference_id",
        ),
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
    )

    inventory_batch_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    movement_type: Mapped[StockMovementType] = mapped_column(
        SQLAlchemyEnum(
            StockMovementType,
            name="stock_movement_type",
            validate_strings=True,
        ),
        nullable=False,
    )

    quantity: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        nullable=False,
    )

    quantity_before: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        nullable=False,
    )

    quantity_after: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        nullable=False,
    )

    reference_type: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    reference_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
    )

    performed_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
