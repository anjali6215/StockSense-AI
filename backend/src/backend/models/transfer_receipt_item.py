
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
    Text,
    Uuid,
    func,
)

from sqlalchemy.orm import Mapped, mapped_column

from backend.database.base import Base
from backend.models.mixins import UUIDMixin


class TransferReceiptItem(UUIDMixin, Base):

    __tablename__ = "transfer_receipt_items"

    
    __table_args__ = (

        # Unique constraint

        UniqueConstraint(
            "organization_id",
            "receipt_id",
            "transfer_item_id",
            name="uq_transfer_receipt_items_receipt_item",
        ),

        # Tenant-safe relationships

        ForeignKeyConstraint(
            ["organization_id", "receipt_id"],
            ["transfer_receipts.organization_id", "transfer_receipts.id"],
            name="fk_transfer_receipt_items_organization_receipt",
            ondelete="RESTRICT",
        ),

        ForeignKeyConstraint(
            ["organization_id", "transfer_item_id"],
            ["stock_transfer_items.organization_id", "stock_transfer_items.id"],
            name="fk_transfer_receipt_items_organization_item",
            ondelete="RESTRICT",
        ),

        ForeignKeyConstraint(
            ["organization_id", "destination_batch_id"],
            ["inventory_batches.organization_id", "inventory_batches.id"],
            name="fk_transfer_receipt_items_organization_batch",
            ondelete="RESTRICT",
        ),

        # Quantity constraints

        CheckConstraint(
            "accepted_quantity >= 0",
            name="ck_transfer_receipt_items_accepted_nonnegative",
        ),

        CheckConstraint(
            "damaged_quantity >= 0",
            name="ck_transfer_receipt_items_damaged_nonnegative",
        ),

        CheckConstraint(
            "missing_quantity >= 0",
            name="ck_transfer_receipt_items_missing_nonnegative",
        ),

        CheckConstraint(
            """
            accepted_quantity
            + damaged_quantity
            + missing_quantity > 0
            """,
            name="ck_transfer_receipt_items_total_positive",
        ),

        # Destination batch consistency

        CheckConstraint(
            """
            (
                accepted_quantity > 0
                AND destination_batch_id IS NOT NULL
            )
            OR
            (
                accepted_quantity = 0
                AND destination_batch_id IS NULL
            )
            """,
            name="ck_transfer_receipt_items_destination_valid",
        ),

        # Indexes

        Index(
            "ix_transfer_receipt_items_org_transfer_item",
            "organization_id",
            "transfer_item_id",
        ),

        Index(
            "ix_transfer_receipt_items_org_batch",
            "organization_id",
            "destination_batch_id",
        ),
    )


    # Relationships

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
    )

    receipt_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    transfer_item_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    destination_batch_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
    )

    # Quantity tracking

    accepted_quantity: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        default=Decimal("0.000"),
        server_default="0",
        nullable=False,
    )

    damaged_quantity: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        default=Decimal("0.000"),
        server_default="0",
        nullable=False,
    )

    missing_quantity: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        default=Decimal("0.000"),
        server_default="0",
        nullable=False,
    )

    # Additional information

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
