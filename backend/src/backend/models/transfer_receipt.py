
import uuid
from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)

from sqlalchemy.orm import Mapped, mapped_column

from backend.database.base import Base
from backend.models.mixins import UUIDMixin


class TransferReceipt(UUIDMixin, Base):

    __tablename__ = "transfer_receipts"

    __table_args__ = (

        # Unique constraint

        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_transfer_receipts_organization_id",
        ),

        # Tenant-safe transfer relationship

        ForeignKeyConstraint(
            ["organization_id", "transfer_id"],
            ["stock_transfers.organization_id", "stock_transfers.id"],
            name="fk_transfer_receipts_organization_transfer",
            ondelete="RESTRICT",
        ),

        # Tenant-safe employee relationship

        ForeignKeyConstraint(
            ["organization_id", "received_by"],
            ["users.organization_id", "users.id"],
            name="fk_transfer_receipts_organization_receiver",
            ondelete="RESTRICT",
        ),

        # Indexes

        Index(
            "ix_transfer_receipts_org_transfer",
            "organization_id",
            "transfer_id",
        ),

        Index(
            "ix_transfer_receipts_org_received_at",
            "organization_id",
            "received_at",
        ),

        Index(
            "ix_transfer_receipts_org_received_by",
            "organization_id",
            "received_by",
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

    received_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    # Receipt information

    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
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
