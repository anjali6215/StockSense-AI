
import uuid
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    Text,
    UniqueConstraint,
    Uuid,
)

from sqlalchemy.orm import Mapped, mapped_column

from backend.database.base import Base
from backend.models.mixins import UUIDMixin, TimestampMixin


class StockTransferItem(UUIDMixin, TimestampMixin, Base):

    __tablename__ = "stock_transfer_items"

    __table_args__ = (

        # Unique constraints

        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_stock_transfer_items_organization_id",
        ),

        # Tenant-safe relationships

        ForeignKeyConstraint(
            ["organization_id", "transfer_id"],
            ["stock_transfers.organization_id", "stock_transfers.id"],
            name="fk_stock_transfer_items_organization_transfer",
            ondelete="RESTRICT",
        ),

        ForeignKeyConstraint(
            ["organization_id", "product_id"],
            ["products.organization_id", "products.id"],
            name="fk_stock_transfer_items_organization_product",
            ondelete="RESTRICT",
        ),

        ForeignKeyConstraint(
            ["organization_id", "source_batch_id"],
            ["inventory_batches.organization_id", "inventory_batches.id"],
            name="fk_stock_transfer_items_organization_batch",
            ondelete="RESTRICT",
        ),

        # Quantity constraints

        CheckConstraint(
            "requested_quantity > 0",
            name="ck_stock_transfer_items_requested_positive",
        ),

        CheckConstraint(
            "approved_quantity >= 0",
            name="ck_stock_transfer_items_approved_nonnegative",
        ),

        CheckConstraint(
            "dispatched_quantity >= 0",
            name="ck_stock_transfer_items_dispatched_nonnegative",
        ),

        CheckConstraint(
            "received_quantity >= 0",
            name="ck_stock_transfer_items_received_nonnegative",
        ),

        CheckConstraint(
            "damaged_quantity >= 0",
            name="ck_stock_transfer_items_damaged_nonnegative",
        ),

        CheckConstraint(
            "missing_quantity >= 0",
            name="ck_stock_transfer_items_missing_nonnegative",
        ),

        CheckConstraint(
            "approved_quantity <= requested_quantity",
            name="ck_stock_transfer_items_approved_valid",
        ),

        CheckConstraint(
            "dispatched_quantity <= approved_quantity",
            name="ck_stock_transfer_items_dispatched_valid",
        ),

        CheckConstraint(
            """
            received_quantity
            + damaged_quantity
            + missing_quantity
            <= dispatched_quantity
            """,
            name="ck_stock_transfer_items_reconciled_valid",
        ),

        # Financial constraint

        CheckConstraint(
            "unit_cost >= 0",
            name="ck_stock_transfer_items_unit_cost_nonnegative",
        ),

        # Indexes

        Index(
            "ix_stock_transfer_items_org_transfer",
            "organization_id",
            "transfer_id",
        ),

        Index(
            "ix_stock_transfer_items_org_product",
            "organization_id",
            "product_id",
        ),

        Index(
            "ix_stock_transfer_items_org_batch",
            "organization_id",
            "source_batch_id",
        ),
    )

    # Relationships

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
    )

    transfer_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    product_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    source_batch_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    # Quantity tracking

    requested_quantity: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        nullable=False,
    )

    approved_quantity: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        default=Decimal("0.000"),
        server_default="0",
        nullable=False,
    )

    dispatched_quantity: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        default=Decimal("0.000"),
        server_default="0",
        nullable=False,
    )

    received_quantity: Mapped[Decimal] = mapped_column(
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

    # Financial information

    unit_cost: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

