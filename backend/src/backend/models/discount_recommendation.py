
from datetime import datetime
from decimal import Decimal
from uuid import UUID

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
    Enum as SQLAlchemyEnum,
)

from sqlalchemy.orm import Mapped, mapped_column

from backend.database.base import Base
from backend.models.mixins import UUIDMixin
from backend.models.enums import RecommendationStatus


class DiscountRecommendation(UUIDMixin, Base):

    __tablename__ = "discount_recommendations"

    __table_args__ = (

        # Organization-level reference constraint

        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_discount_recommendations_org_id",
        ),

        # One discount recommendation per risk prediction

        UniqueConstraint(
            "organization_id",
            "expiry_risk_prediction_id",
            name="uq_discount_recommendations_org_prediction",
        ),

        # Organization-level inventory batch reference

        ForeignKeyConstraint(
            ["organization_id", "inventory_batch_id"],
            ["inventory_batches.organization_id",
             "inventory_batches.id"],
            name="fk_discount_recommendations_org_batch",
            ondelete="RESTRICT",
        ),

        # Organization-level expiry risk reference

        ForeignKeyConstraint(
            ["organization_id", "expiry_risk_prediction_id"],
            ["expiry_risk_predictions.organization_id",
             "expiry_risk_predictions.id"],
            name="fk_discount_recommendations_org_prediction",
            ondelete="RESTRICT",
        ),

        # Organization-level reviewer reference

        ForeignKeyConstraint(
            ["organization_id", "reviewed_by"],
            ["users.organization_id", "users.id"],
            name="fk_discount_recommendations_org_reviewer",
            ondelete="RESTRICT",
        ),

        # Original price must be positive

        CheckConstraint(
            "original_price > 0",
            name="ck_discount_rec_original_positive",
        ),

        # Recommended price cannot be negative

        CheckConstraint(
            "recommended_price >= 0",
            name="ck_discount_rec_price_nonnegative",
        ),

        # Purchase cost cannot be negative

        CheckConstraint(
            "unit_cost >= 0",
            name="ck_discount_rec_cost_nonnegative",
        ),

        # Recommended price cannot exceed original price

        CheckConstraint(
            "recommended_price <= original_price",
            name="ck_discount_rec_price_valid",
        ),

        # Discount must be greater than zero and at most 100

        CheckConstraint(
            """
            discount_percentage > 0
            AND discount_percentage <= 100
            """,
            name="ck_discount_rec_percentage_range",
        ),

        # Validate discounted price calculation

        CheckConstraint(
            """
            recommended_price = ROUND(
                original_price *
                (100 - discount_percentage) / 100,
                2
            )
            """,
            name="ck_discount_rec_price_calculation",
        ),

        # Approved, rejected and applied recommendations
        # must have reviewer information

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
            name="ck_discount_rec_review_valid",
        ),

        # Reviewer and review timestamp must exist together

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
            name="ck_discount_rec_review_complete",
        ),

        # Validity must extend beyond generation time

        CheckConstraint(
            "valid_until > generated_at",
            name="ck_discount_rec_validity",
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
            name="ck_discount_rec_review_time_valid",
        ),

        # Indexes

        Index(
            "ix_discount_rec_org_batch",
            "organization_id",
            "inventory_batch_id",
        ),

        Index(
            "ix_discount_rec_org_status",
            "organization_id",
            "status",
        ),

        Index(
            "ix_discount_rec_org_valid_until",
            "organization_id",
            "valid_until",
        ),

        Index(
            "ix_discount_rec_org_generated_at",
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

    expiry_risk_prediction_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    original_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    recommended_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    unit_cost: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    discount_percentage: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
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
