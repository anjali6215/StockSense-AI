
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
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy import Enum as SQLAlchemyEnum
from sqlalchemy.orm import Mapped, mapped_column

from backend.database.base import Base
from backend.models.mixins import UUIDMixin, TimestampMixin
from backend.models.enums import PaymentMethod, SaleStatus


class Sale(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "sales"

    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "invoice_number",
            name="uq_sales_organization_invoice",
        ),

        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_sales_organization_id",
        ),

        ForeignKeyConstraint(
            ["organization_id", "branch_id"],
            ["branches.organization_id", "branches.id"],
            name="fk_sales_organization_branch",
            ondelete="RESTRICT",
        ),

        ForeignKeyConstraint(
            ["organization_id", "sold_by"],
            ["users.organization_id", "users.id"],
            name="fk_sales_organization_user",
            ondelete="RESTRICT",
        ),

        CheckConstraint(
            "subtotal >= 0",
            name="ck_sales_subtotal_nonnegative",
        ),

        CheckConstraint(
            "discount_amount >= 0",
            name="ck_sales_discount_nonnegative",
        ),

        CheckConstraint(
            "tax_amount >= 0",
            name="ck_sales_tax_nonnegative",
        ),

        CheckConstraint(
            "total_amount >= 0",
            name="ck_sales_total_nonnegative",
        ),

        CheckConstraint(
            "discount_amount <= subtotal",
            name="ck_sales_discount_valid",
        ),

        CheckConstraint(
            "total_amount = subtotal - discount_amount + tax_amount",
            name="ck_sales_total_calculation",
        ),

        Index(
            "ix_sales_org_branch_sold_at",
            "organization_id",
            "branch_id",
            "sold_at",
        ),

        Index(
            "ix_sales_org_sold_by",
            "organization_id",
            "sold_by",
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

    sold_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    invoice_number: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    subtotal: Mapped[Decimal] = mapped_column(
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

    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    payment_method: Mapped[PaymentMethod] = mapped_column(
        SQLAlchemyEnum(
            PaymentMethod,
            name="payment_method",
            validate_strings=True,
        ),
        nullable=False,
    )

    status: Mapped[SaleStatus] = mapped_column(
        SQLAlchemyEnum(
            SaleStatus,
            name="sale_status",
            validate_strings=True,
        ),
        default=SaleStatus.COMPLETED,
        server_default=SaleStatus.COMPLETED.value,
        nullable=False,
    )

    sold_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

