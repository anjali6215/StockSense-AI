
import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy import Enum as SQLAlchemyEnum
from sqlalchemy.orm import Mapped, mapped_column

from backend.database.base import Base
from backend.models.mixins import UUIDMixin, TimestampMixin
from backend.models.enums import InventoryBatchStatus


class InventoryBatch(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "inventory_batches"

    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_inventory_batches_organization_id",
        ),

        ForeignKeyConstraint(
            ["organization_id", "branch_id"],
            ["branches.organization_id", "branches.id"],
            name="fk_inventory_batches_organization_branch",
            ondelete="RESTRICT",
        ),

        ForeignKeyConstraint(
            ["organization_id", "product_id"],
            ["products.organization_id", "products.id"],
            name="fk_inventory_batches_organization_product",
            ondelete="RESTRICT",
        ),

        ForeignKeyConstraint(
            ["organization_id", "supplier_id"],
            ["suppliers.organization_id", "suppliers.id"],
            name="fk_inventory_batches_organization_supplier",
            ondelete="RESTRICT",
        ),

        CheckConstraint(
            "initial_quantity > 0",
            name="ck_inventory_batches_initial_quantity_positive",
        ),

        CheckConstraint(
            "current_quantity >= 0",
            name="ck_inventory_batches_current_quantity_nonnegative",
        ),

        CheckConstraint(
            "reserved_quantity >= 0",
            name="ck_inventory_batches_reserved_quantity_nonnegative",
        ),

        CheckConstraint(
            "blocked_quantity >= 0",
            name="ck_inventory_batches_blocked_quantity_nonnegative",
        ),

        CheckConstraint(
            "reserved_quantity + blocked_quantity <= current_quantity",
            name="ck_inventory_batches_allocated_quantity",
        ),

        CheckConstraint(
            "purchase_price >= 0",
            name="ck_inventory_batches_purchase_price_nonnegative",
        ),

        CheckConstraint(
            "manufacturing_date IS NULL OR "
            "expiry_date IS NULL OR "
            "expiry_date > manufacturing_date",
            name="ck_inventory_batches_valid_dates",
        ),

        Index(
            "ix_inventory_batches_org_branch_product",
            "organization_id",
            "branch_id",
            "product_id",
        ),

        Index(
            "ix_inventory_batches_org_branch_expiry",
            "organization_id",
            "branch_id",
            "expiry_date",
        ),
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
    )

    branch_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    product_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    supplier_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
    )

    batch_number: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    manufacturing_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    expiry_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    initial_quantity: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        nullable=False,
    )

    current_quantity: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        nullable=False,
    )

    reserved_quantity: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        default=Decimal("0.000"),
        server_default="0",
        nullable=False,
    )

    blocked_quantity: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        default=Decimal("0.000"),
        server_default="0",
        nullable=False,
    )

    purchase_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    status: Mapped[InventoryBatchStatus] = mapped_column(
        SQLAlchemyEnum(
            InventoryBatchStatus,
            name="inventory_batch_status",
            validate_strings=True,
        ),
        default=InventoryBatchStatus.AVAILABLE,
        server_default=InventoryBatchStatus.AVAILABLE.value,
        nullable=False,
    )
