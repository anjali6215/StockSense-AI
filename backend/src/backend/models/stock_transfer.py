
import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum as SQLAlchemyEnum,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)

from sqlalchemy.orm import Mapped, mapped_column

from backend.database.base import Base
from backend.models.mixins import UUIDMixin, TimestampMixin
from backend.models.enums import TransferStatus


class StockTransfer(UUIDMixin, TimestampMixin, Base):

    __tablename__ = "stock_transfers"

    __table_args__ = (

        # Unique constraints

        UniqueConstraint(
            "organization_id",
            "transfer_number",
            name="uq_stock_transfers_organization_number",
        ),

        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_stock_transfers_organization_id",
        ),

        # Tenant-safe branch relationships

        ForeignKeyConstraint(
            ["organization_id", "source_branch_id"],
            ["branches.organization_id", "branches.id"],
            name="fk_stock_transfers_organization_source",
            ondelete="RESTRICT",
        ),

        ForeignKeyConstraint(
            ["organization_id", "destination_branch_id"],
            ["branches.organization_id", "branches.id"],
            name="fk_stock_transfers_organization_destination",
            ondelete="RESTRICT",
        ),

        # Tenant-safe employee relationships

        ForeignKeyConstraint(
            ["organization_id", "requested_by"],
            ["users.organization_id", "users.id"],
            name="fk_stock_transfers_organization_requester",
            ondelete="RESTRICT",
        ),

        ForeignKeyConstraint(
            ["organization_id", "approved_by"],
            ["users.organization_id", "users.id"],
            name="fk_stock_transfers_organization_approver",
            ondelete="RESTRICT",
        ),

        ForeignKeyConstraint(
            ["organization_id", "dispatched_by"],
            ["users.organization_id", "users.id"],
            name="fk_stock_transfers_organization_dispatcher",
            ondelete="RESTRICT",
        ),

        ForeignKeyConstraint(
            ["organization_id", "received_by"],
            ["users.organization_id", "users.id"],
            name="fk_stock_transfers_organization_receiver",
            ondelete="RESTRICT",
        ),

        # Check constraints

        CheckConstraint(
            "source_branch_id <> destination_branch_id",
            name="ck_stock_transfers_different_branches",
        ),

        CheckConstraint(
            "estimated_transport_cost >= 0",
            name="ck_stock_transfers_estimated_cost_nonnegative",
        ),

        CheckConstraint(
            "actual_transport_cost >= 0",
            name="ck_stock_transfers_actual_cost_nonnegative",
        ),

        # Indexes

        Index(
            "ix_stock_transfers_org_source_status",
            "organization_id",
            "source_branch_id",
            "status",
        ),

        Index(
            "ix_stock_transfers_org_destination_status",
            "organization_id",
            "destination_branch_id",
            "status",
        ),

        Index(
            "ix_stock_transfers_org_created_at",
            "organization_id",
            "created_at",
        ),
    )

    # Basic information

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
    )

    transfer_number: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    source_branch_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    destination_branch_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    status: Mapped[TransferStatus] = mapped_column(
        SQLAlchemyEnum(
            TransferStatus,
            name="transfer_status",
            validate_strings=True,
        ),
        default=TransferStatus.PENDING,
        server_default=TransferStatus.PENDING.value,
        nullable=False,
    )

    # Employee tracking

    requested_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    approved_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
    )

    dispatched_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
    )

    received_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
    )

    # Transportation information

    estimated_transport_cost: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
    )

    actual_transport_cost: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
    )

    expected_arrival_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Transfer timestamps

    approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    dispatched_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    received_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

