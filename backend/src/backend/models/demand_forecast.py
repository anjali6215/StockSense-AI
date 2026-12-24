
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
    String,
    UniqueConstraint,
    Uuid,
    func,
)

from sqlalchemy.orm import Mapped, mapped_column

from backend.database.base import Base
from backend.models.mixins import UUIDMixin


class DemandForecast(UUIDMixin, Base):

    __tablename__ = "demand_forecasts"

    __table_args__ = (

        # Prevent duplicate predictions within a forecast run

        UniqueConstraint(
            "organization_id",
            "forecast_run_id",
            "branch_id",
            "product_id",
            "forecast_date",
            name="uq_demand_forecasts_run_branch_product_date",
        ),

        # Organization-level branch reference

        ForeignKeyConstraint(
            ["organization_id", "branch_id"],
            ["branches.organization_id", "branches.id"],
            name="fk_demand_forecasts_organization_branch",
            ondelete="RESTRICT",
        ),

        # Organization-level product reference

        ForeignKeyConstraint(
            ["organization_id", "product_id"],
            ["products.organization_id", "products.id"],
            name="fk_demand_forecasts_organization_product",
            ondelete="RESTRICT",
        ),

        # Organization-level forecast run reference

        ForeignKeyConstraint(
            ["organization_id", "forecast_run_id"],
            ["forecast_runs.organization_id", "forecast_runs.id"],
            name="fk_demand_forecasts_organization_run",
            ondelete="RESTRICT",
        ),

        # Predicted demand cannot be negative

        CheckConstraint(
            "predicted_quantity >= 0",
            name="ck_demand_forecasts_quantity_nonnegative",
        ),

        # Lower bound cannot be negative

        CheckConstraint(
            "lower_bound >= 0",
            name="ck_demand_forecasts_lower_nonnegative",
        ),

        # Upper bound cannot be negative

        CheckConstraint(
            "upper_bound >= 0",
            name="ck_demand_forecasts_upper_nonnegative",
        ),

        # Lower bound cannot exceed predicted demand

        CheckConstraint(
            """
            lower_bound IS NULL
            OR lower_bound <= predicted_quantity
            """,
            name="ck_demand_forecasts_lower_valid",
        ),

        # Upper bound cannot be below predicted demand

        CheckConstraint(
            """
            upper_bound IS NULL
            OR upper_bound >= predicted_quantity
            """,
            name="ck_demand_forecasts_upper_valid",
        ),

        # Both bounds must be provided together

        CheckConstraint(
            """
            (
                lower_bound IS NULL
                AND upper_bound IS NULL
            )
            OR
            (
                lower_bound IS NOT NULL
                AND upper_bound IS NOT NULL
            )
            """,
            name="ck_demand_forecasts_bounds_complete",
        ),

        # Indexes

        Index(
            "ix_demand_forecasts_org_branch_product_date",
            "organization_id",
            "branch_id",
            "product_id",
            "forecast_date",
        ),

        Index(
            "ix_demand_forecasts_org_run",
            "organization_id",
            "forecast_run_id",
        ),

        Index(
            "ix_demand_forecasts_org_generated_at",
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

    forecast_run_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    forecast_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    predicted_quantity: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        nullable=False,
    )

    lower_bound: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 3),
        nullable=True,
    )

    upper_bound: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 3),
        nullable=True,
    )

    model_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    model_version: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
