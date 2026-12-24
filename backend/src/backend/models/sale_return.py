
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
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.database.base import Base
from backend.models.mixins import UUIDMixin


class SaleReturn(UUIDMixin, Base):
    __tablename__ = "sale_returns"

    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_sale_returns_organization_id",
        ),

        ForeignKeyConstraint(
            ["organization_id", "sale_id"],
            ["sales.organization_id", "sales.id"],
            name="fk_sale_returns_organization_sale",
            ondelete="RESTRICT",
        ),

        ForeignKeyConstraint(
            ["organization_id", "returned_by"],
            ["users.organization_id", "users.id"],
            name="fk_sale_returns_organization_user",
            ondelete="RESTRICT",
        ),

        CheckConstraint(
            "refund_amount >= 0",
            name="ck_sale_returns_refund_nonnegative",
        ),

        Index(
            "ix_sale_returns_org_sale",
            "organization_id",
            "sale_id",
        ),

        Index(
            "ix_sale_returns_org_returned_at",
            "organization_id",
            "returned_at",
        ),

        Index(
            "ix_sale_returns_org_returned_by",
            "organization_id",
            "returned_by",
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

    returned_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    refund_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    returned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
