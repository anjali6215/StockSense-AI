
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    Numeric,
    UniqueConstraint,
    Uuid,
    func,
    Enum as SQLAlchemyEnum,
)

from sqlalchemy.orm import Mapped, mapped_column

from backend.database.base import Base
from backend.models.mixins import UUIDMixin
from backend.models.enums import RiskLevel


class ExpiryRiskPrediction(UUIDMixin, Base):

    __tablename__ = "expiry_risk_predictions"

    __table_args__ = (

        # Organization-level reference constraint

        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_expiry_risk_predictions_organization_id",
        ),

        # One prediction per batch per forecast run

        UniqueConstraint(
            "organization_id",
            "forecast_run_id",
            "inventory_batch_id",
            name="uq_expiry_risk_predictions_run_batch",
        ),

        # Organization-level inventory batch reference

        ForeignKeyConstraint(
            ["organization_id", "inventory_batch_id"],
            ["inventory_batches.organization_id",
             "inventory_batches.id"],
            name="fk_expiry_risk_predictions_org_batch",
            ondelete="RESTRICT",
        ),

        # Organization-level forecast run reference

        ForeignKeyConstraint(
            ["organization_id", "forecast_run_id"],
            ["forecast_runs.organization_id",
             "forecast_runs.id"],
            name="fk_expiry_risk_predictions_org_run",
            ondelete="RESTRICT",
        ),

        # Stock quantity cannot be negative

        CheckConstraint(
            "stock_quantity >= 0",
            name="ck_expiry_risk_stock_nonnegative",
        ),

        # Remaining selling days cannot be negative

        CheckConstraint(
            "days_until_expiry >= 0",
            name="ck_expiry_risk_days_nonnegative",
        ),

        # Expected sales cannot be negative

        CheckConstraint(
            "expected_sales >= 0",
            name="ck_expiry_risk_sales_nonnegative",
        ),

        # Expected sales cannot exceed available stock

        CheckConstraint(
            "expected_sales <= stock_quantity",
            name="ck_expiry_risk_sales_valid",
        ),

        # Predicted wastage cannot be negative

        CheckConstraint(
            "predicted_wastage_quantity >= 0",
            name="ck_expiry_risk_wastage_nonnegative",
        ),

        # Validate predicted wastage calculation

        CheckConstraint(
            """
            predicted_wastage_quantity =
            stock_quantity - expected_sales
            """,
            name="ck_expiry_risk_wastage_calculation",
        ),

        # Risk percentage must be between 0 and 100

        CheckConstraint(
            "risk_percentage BETWEEN 0 AND 100",
            name="ck_expiry_risk_percentage_range",
        ),

        # Validate risk percentage calculation

        CheckConstraint(
            """
            risk_percentage = CASE
                WHEN stock_quantity = 0 THEN 0
                ELSE ROUND(
                    predicted_wastage_quantity
                    * 100 / stock_quantity,
                    2
                )
            END
            """,
            name="ck_expiry_risk_percentage_calculation",
        ),

        # Validate risk classification

        CheckConstraint(
            """
            (
                risk_percentage = 0
                AND risk_level = 'NONE'
            )
            OR (
                risk_percentage > 0
                AND risk_percentage < 20
                AND risk_level = 'LOW'
            )
            OR (
                risk_percentage >= 20
                AND risk_percentage < 50
                AND risk_level = 'MEDIUM'
            )
            OR (
                risk_percentage >= 50
                AND risk_percentage < 75
                AND risk_level = 'HIGH'
            )
            OR (
                risk_percentage >= 75
                AND risk_percentage <= 100
                AND risk_level = 'CRITICAL'
            )
            """,
            name="ck_expiry_risk_level_valid",
        ),

        # No expected sales without remaining selling days

        CheckConstraint(
            """
            days_until_expiry > 0
            OR expected_sales = 0
            """,
            name="ck_expiry_risk_expired_sales_valid",
        ),

        # Unit cost cannot be negative

        CheckConstraint(
            "unit_cost >= 0",
            name="ck_expiry_risk_unit_cost_nonnegative",
        ),

        # Estimated loss cannot be negative

        CheckConstraint(
            "estimated_loss >= 0",
            name="ck_expiry_risk_loss_nonnegative",
        ),

        # Validate estimated financial loss

        CheckConstraint(
            """
            estimated_loss = ROUND(
                predicted_wastage_quantity * unit_cost,
                2
            )
            """,
            name="ck_expiry_risk_loss_calculation",
        ),

        # Indexes

        Index(
            "ix_expiry_risk_org_batch_generated",
            "organization_id",
            "inventory_batch_id",
            "generated_at",
        ),

        Index(
            "ix_expiry_risk_org_run",
            "organization_id",
            "forecast_run_id",
        ),

        Index(
            "ix_expiry_risk_org_level",
            "organization_id",
            "risk_level",
        ),

        Index(
            "ix_expiry_risk_org_generated_at",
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

    inventory_batch_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    forecast_run_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    stock_quantity: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        nullable=False,
    )

    days_until_expiry: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    expected_sales: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        nullable=False,
    )

    predicted_wastage_quantity: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        nullable=False,
    )

    risk_percentage: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False,
    )

    risk_level: Mapped[RiskLevel] = mapped_column(
        SQLAlchemyEnum(
            RiskLevel,
            name="risk_level",
            validate_strings=True,
        ),
        nullable=False,
    )

    unit_cost: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    estimated_loss: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
