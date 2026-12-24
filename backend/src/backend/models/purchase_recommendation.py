
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    Text,
    UniqueConstraint,
    Uuid,
    func,
    Enum as SQLAlchemyEnum,
)

from sqlalchemy.orm import Mapped, mapped_column

from backend.database.base import Base
from backend.models.mixins import UUIDMixin
from backend.models.enums import RecommendationStatus


class PurchaseRecommendation(UUIDMixin, Base):

    __tablename__ = "purchase_recommendations"

    __table_args__ = (

        # Organization-level reference constraint

        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_purchase_recommendations_org_id",
        ),

        # Prevent duplicate recommendations
        # for the same forecast period

        UniqueConstraint(
            "organization_id",
            "forecast_run_id",
            "branch_id",
            "product_id",
            "forecast_start_date",
            "forecast_end_date",
            name="uq_purchase_rec_run_branch_product_period",
        ),

        # Organization-level branch reference

        ForeignKeyConstraint(
            ["organization_id", "branch_id"],
            ["branches.organization_id", "branches.id"],
            name="fk_purchase_rec_org_branch",
            ondelete="RESTRICT",
        ),

        # Organization-level product reference

        ForeignKeyConstraint(
            ["organization_id", "product_id"],
            ["products.organization_id", "products.id"],
            name="fk_purchase_rec_org_product",
            ondelete="RESTRICT",
        ),

        # Organization-level supplier reference

        ForeignKeyConstraint(
            ["organization_id", "supplier_id"],
            ["suppliers.organization_id", "suppliers.id"],
            name="fk_purchase_rec_org_supplier",
            ondelete="RESTRICT",
        ),

        # Organization-level forecast run reference

        ForeignKeyConstraint(
            ["organization_id", "forecast_run_id"],
            ["forecast_runs.organization_id",
             "forecast_runs.id"],
            name="fk_purchase_rec_org_run",
            ondelete="RESTRICT",
        ),

        # Organization-level reviewer reference

        ForeignKeyConstraint(
            ["organization_id", "reviewed_by"],
            ["users.organization_id", "users.id"],
            name="fk_purchase_rec_org_reviewer",
            ondelete="RESTRICT",
        ),

        # Validate forecast period

        CheckConstraint(
            "forecast_end_date >= forecast_start_date",
            name="ck_purchase_rec_forecast_period",
        ),

        # Predicted demand cannot be negative

        CheckConstraint(
            "predicted_demand >= 0",
            name="ck_purchase_rec_demand_nonnegative",
        ),

        # Usable stock cannot be negative

        CheckConstraint(
            "usable_stock >= 0",
            name="ck_purchase_rec_usable_nonnegative",
        ),

        # Incoming stock cannot be negative

        CheckConstraint(
            "incoming_stock >= 0",
            name="ck_purchase_rec_incoming_nonnegative",
        ),

        # Safety stock cannot be negative

        CheckConstraint(
            "safety_stock >= 0",
            name="ck_purchase_rec_safety_nonnegative",
        ),

        # Recommended quantity must be positive

        CheckConstraint(
            "recommended_quantity > 0",
            name="ck_purchase_rec_quantity_positive",
        ),

        # Estimated unit cost cannot be negative

        CheckConstraint(
            "estimated_unit_cost >= 0",
            name="ck_purchase_rec_unit_cost_nonnegative",
        ),

        # Estimated total cost cannot be negative

        CheckConstraint(
            "estimated_total_cost >= 0",
            name="ck_purchase_rec_total_cost_nonnegative",
        ),

        # Validate estimated total cost calculation

        CheckConstraint(
            """
            estimated_total_cost = ROUND(
                recommended_quantity *
                estimated_unit_cost,
                2
            )
            """,
            name="ck_purchase_rec_cost_calculation",
        ),

        # Reviewed recommendations require
        # reviewer information

        CheckConstraint(
            """
            status NOT IN (
                'APPROVED',
                'REJECTED',
                'APPLIED'
            )
            OR (
                reviewed_by IS NOT NULL
                AND reviewed_at IS NOT NULL
            )
            """,
            name="ck_purchase_rec_review_valid",
        ),

        # Reviewer and review timestamp
        # must exist together

        CheckConstraint(
            """
            (
                reviewed_by IS NULL
                AND reviewed_at IS NULL
            )
            OR (
                reviewed_by IS NOT NULL
                AND reviewed_at IS NOT NULL
            )
            """,
            name="ck_purchase_rec_review_complete",
        ),

        # Validity must extend beyond generation time

        CheckConstraint(
            "valid_until > generated_at",
            name="ck_purchase_rec_validity",
        ),

        # Review must occur within the validity period

        CheckConstraint(
            """
            reviewed_at IS NULL
            OR (
                reviewed_at >= generated_at
                AND reviewed_at <= valid_until
            )
            """,
            name="ck_purchase_rec_review_time_valid",
        ),

        # Applied recommendations require a supplier

        CheckConstraint(
            """
            status <> 'APPLIED'
            OR supplier_id IS NOT NULL
            """,
            name="ck_purchase_rec_applied_supplier",
        ),

        # Indexes

        Index(
            "ix_purchase_rec_org_branch_product",
            "organization_id",
            "branch_id",
            "product_id",
        ),

        Index(
            "ix_purchase_rec_org_supplier",
            "organization_id",
            "supplier_id",
        ),

        Index(
            "ix_purchase_rec_org_status",
            "organization_id",
            "status",
        ),

        Index(
            "ix_purchase_rec_org_run",
            "organization_id",
            "forecast_run_id",
        ),

        Index(
            "ix_purchase_rec_org_valid_until",
            "organization_id",
            "valid_until",
        ),

        Index(
            "ix_purchase_rec_org_generated_at",
            "organization_id",
            "generated_at",
        ),
    )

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

    supplier_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
    )

    forecast_run_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    forecast_start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    forecast_end_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    predicted_demand: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        nullable=False,
    )

    usable_stock: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        nullable=False,
    )

    incoming_stock: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        nullable=False,
    )

    safety_stock: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        nullable=False,
    )

    recommended_quantity: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        nullable=False,
    )

    estimated_unit_cost: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    estimated_total_cost: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    reason: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    status: Mapped[RecommendationStatus] = mapped_column(
        SQLAlchemyEnum(
            RecommendationStatus,
            name="recommendation_status",
            validate_strings=True,
        ),
        default=RecommendationStatus.PENDING,
        server_default="PENDING",
        nullable=False,
    )

    reviewed_by: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
    )

    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    valid_until: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

