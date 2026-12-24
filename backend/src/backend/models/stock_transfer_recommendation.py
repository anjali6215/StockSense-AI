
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


class StockTransferRecommendation(UUIDMixin, Base):

    __tablename__ = "stock_transfer_recommendations"

    __table_args__ = (

        # Organization-level reference constraint

        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_stock_transfer_rec_org_id",
        ),

        # Prevent duplicate recommendations
        # for the same prediction and destination

        UniqueConstraint(
            "organization_id",
            "expiry_risk_prediction_id",
            "destination_branch_id",
            name="uq_stock_transfer_rec_prediction_destination",
        ),

        # Organization-level expiry risk reference

        ForeignKeyConstraint(
            ["organization_id", "expiry_risk_prediction_id"],
            ["expiry_risk_predictions.organization_id",
             "expiry_risk_predictions.id"],
            name="fk_stock_transfer_rec_org_prediction",
            ondelete="RESTRICT",
        ),

        # Organization-level source batch reference

        ForeignKeyConstraint(
            ["organization_id", "source_batch_id"],
            ["inventory_batches.organization_id",
             "inventory_batches.id"],
            name="fk_stock_transfer_rec_org_batch",
            ondelete="RESTRICT",
        ),

        # Organization-level destination branch reference

        ForeignKeyConstraint(
            ["organization_id", "destination_branch_id"],
            ["branches.organization_id", "branches.id"],
            name="fk_stock_transfer_rec_org_destination",
            ondelete="RESTRICT",
        ),

        # Organization-level reviewer reference

        ForeignKeyConstraint(
            ["organization_id", "reviewed_by"],
            ["users.organization_id", "users.id"],
            name="fk_stock_transfer_rec_org_reviewer",
            ondelete="RESTRICT",
        ),

        # Organization-level actual stock transfer reference

        ForeignKeyConstraint(
            ["organization_id", "stock_transfer_id"],
            ["stock_transfers.organization_id",
             "stock_transfers.id"],
            name="fk_stock_transfer_rec_org_transfer",
            ondelete="RESTRICT",
        ),

        # Recommended quantity must be positive

        CheckConstraint(
            "recommended_quantity > 0",
            name="ck_stock_transfer_rec_quantity_positive",
        ),

        # Transportation cost cannot be negative

        CheckConstraint(
            "estimated_transport_cost >= 0",
            name="ck_stock_transfer_rec_transport_nonnegative",
        ),

        # Estimated loss avoided cannot be negative

        CheckConstraint(
            "estimated_loss_avoided >= 0",
            name="ck_stock_transfer_rec_loss_nonnegative",
        ),

        # Expected arrival cannot precede generation

        CheckConstraint(
            "expected_arrival_at >= generated_at",
            name="ck_stock_transfer_rec_arrival_valid",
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
            name="ck_stock_transfer_rec_review_valid",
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
            name="ck_stock_transfer_rec_review_complete",
        ),

        # Validity must extend beyond generation time

        CheckConstraint(
            "valid_until > generated_at",
            name="ck_stock_transfer_rec_validity",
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
            name="ck_stock_transfer_rec_review_time",
        ),

        # Applied recommendations must reference
        # an actual stock transfer

        CheckConstraint(
            """
            (
                status = 'APPLIED'
                AND stock_transfer_id IS NOT NULL
            )
            OR (
                status <> 'APPLIED'
                AND stock_transfer_id IS NULL
            )
            """,
            name="ck_stock_transfer_rec_applied_transfer",
        ),

        # Indexes

        Index(
            "ix_stock_transfer_rec_org_batch",
            "organization_id",
            "source_batch_id",
        ),

        Index(
            "ix_stock_transfer_rec_org_destination",
            "organization_id",
            "destination_branch_id",
        ),

        Index(
            "ix_stock_transfer_rec_org_status",
            "organization_id",
            "status",
        ),

        Index(
            "ix_stock_transfer_rec_org_transfer",
            "organization_id",
            "stock_transfer_id",
        ),

        Index(
            "ix_stock_transfer_rec_org_valid_until",
            "organization_id",
            "valid_until",
        ),

        Index(
            "ix_stock_transfer_rec_org_generated_at",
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

    expiry_risk_prediction_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    source_batch_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    destination_branch_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    recommended_quantity: Mapped[Decimal] = mapped_column(
        Numeric(12, 3),
        nullable=False,
    )

    estimated_transport_cost: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    estimated_loss_avoided: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    expected_arrival_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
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

    stock_transfer_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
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
