
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum as SQLAlchemyEnum,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    Text,
    Uuid,
    func,
)

from sqlalchemy.orm import Mapped, mapped_column

from backend.database.base import Base

from backend.models.mixins import (
    UUIDMixin,
    TimestampMixin,
)

from backend.models.enums import (
    WastageType,
    WastageStatus,
    DisposalMethod,
)


class WastageRecord(UUIDMixin, TimestampMixin, Base):

    __tablename__ = "wastage_records"

    __table_args__ = (

        # Foreign key constraints

        ForeignKeyConstraint(
            ["organization_id", "branch_id"],
            ["branches.organization_id", "branches.id"],
            name="fk_wastage_records_organization_branch",
            ondelete="RESTRICT",
        ),

        ForeignKeyConstraint(
            ["organization_id", "product_id"],
            ["products.organization_id", "products.id"],
            name="fk_wastage_records_organization_product",
            ondelete="RESTRICT",
        ),

        ForeignKeyConstraint(
            ["organization_id", "inventory_batch_id"],
            [
                "inventory_batches.organization_id",
                "inventory_batches.id",
            ],
            name="fk_wastage_records_organization_batch",
            ondelete="RESTRICT",
        ),

        ForeignKeyConstraint(
            ["organization_id", "transfer_item_id"],
            [
                "stock_transfer_items.organization_id",
                "stock_transfer_items.id",
            ],
            name="fk_wastage_records_organization_transfer_item",
            ondelete="RESTRICT",
        ),

        ForeignKeyConstraint(
            ["organization_id", "reported_by"],
            ["users.organization_id", "users.id"],
            name="fk_wastage_records_organization_reporter",
            ondelete="RESTRICT",
        ),

        ForeignKeyConstraint(
            ["organization_id", "approved_by"],
            ["users.organization_id", "users.id"],
            name="fk_wastage_records_organization_approver",
            ondelete="RESTRICT",
        ),

        # Quantity validation

        CheckConstraint(
            "quantity > 0",
            name="ck_wastage_records_quantity_positive",
        ),

        # Financial validation

        CheckConstraint(
            "unit_cost >= 0",
            name="ck_wastage_records_unit_cost_nonnegative",
        ),

        CheckConstraint(
            "loss_amount >= 0",
            name="ck_wastage_records_loss_nonnegative",
        ),

        CheckConstraint(
            "recovered_amount >= 0",
            name="ck_wastage_records_recovered_nonnegative",
        ),

        CheckConstraint(
            "disposal_cost >= 0",
            name="ck_wastage_records_disposal_cost_nonnegative",
        ),

        CheckConstraint(
            "loss_amount = ROUND(quantity * unit_cost, 2)",
            name="ck_wastage_records_loss_calculation",
        ),

        # Transportation damage validation

        CheckConstraint(
            """
            wastage_type <> 'TRANSPORT_DAMAGE'
            OR transfer_item_id IS NOT NULL
            """,
            name="ck_wastage_records_transfer_reference",
        ),

        # Approval validation

        CheckConstraint(
            """
            status NOT IN ('APPROVED', 'COMPLETED')
            OR (
                approved_by IS NOT NULL
                AND approved_at IS NOT NULL
            )
            """,
            name="ck_wastage_records_approval_valid",
        ),

        # Disposal validation

        CheckConstraint(
            """
            status <> 'COMPLETED'
            OR (
                disposal_method IS NOT NULL
                AND disposed_at IS NOT NULL
            )
            """,
            name="ck_wastage_records_disposal_valid",
        ),

        # Indexes

        Index(
            "ix_wastage_records_org_branch_wasted_at",
            "organization_id",
            "branch_id",
            "wasted_at",
        ),

        Index(
            "ix_wastage_records_org_product",
            "organization_id",
            "product_id",
        ),

        Index(
            "ix_wastage_records_org_batch",
            "organization_id",
            "inventory_batch_id",
        ),

        Index(
            "ix_wastage_records_org_status",
            "organization_id",
            "status",
        ),

        Index(
            "ix_wastage_records_org_transfer_item",
            "organization_id",
            "transfer_item_id",
        ),
    )

    # Organization and inventory references

    organization_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            "organizations.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
    )

    branch_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    product_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    inventory_batch_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    transfer_item_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
    )

    # Wastage details

    quantity: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        nullable=False,
    )

    wastage_type: Mapped[WastageType] = mapped_column(
        SQLAlchemyEnum(
            WastageType,
            name="wastage_type",
            validate_strings=True,
        ),
        nullable=False,
    )

    # Financial details

    unit_cost: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    loss_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    recovered_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal("0.00"),
        server_default="0",
        nullable=False,
    )

    disposal_cost: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        default=Decimal("0.00"),
        server_default="0",
        nullable=False,
    )

    # Disposal details

    disposal_method: Mapped[DisposalMethod | None] = mapped_column(
        SQLAlchemyEnum(
            DisposalMethod,
            name="disposal_method",
            validate_strings=True,
        ),
        nullable=True,
    )

    reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # Employee references

    reported_by: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    approved_by: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
    )

    # Wastage status

    status: Mapped[WastageStatus] = mapped_column(
        SQLAlchemyEnum(
            WastageStatus,
            name="wastage_status",
            validate_strings=True,
        ),
        default=WastageStatus.PENDING,
        server_default=WastageStatus.PENDING.value,
        nullable=False,
    )

    # Wastage timestamps

    wasted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    disposed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
