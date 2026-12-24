
from datetime import date, datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    Enum as SQLAlchemyEnum,
)

from sqlalchemy.orm import Mapped, mapped_column

from backend.database.base import Base

from backend.models.mixins import (
    UUIDMixin,
    TimestampMixin,
)

from backend.models.enums import ForecastRunStatus


class ForecastRun(UUIDMixin, TimestampMixin, Base):

    __tablename__ = "forecast_runs"

    __table_args__ = (

        # Organization-level reference constraint

        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_forecast_runs_organization_id",
        ),

        # Running and completed runs must have a start time

        CheckConstraint(
            """
            status NOT IN ('RUNNING', 'COMPLETED')
            OR started_at IS NOT NULL
            """,
            name="ck_forecast_runs_start_valid",
        ),

        # Completed and failed runs must have an end time

        CheckConstraint(
            """
            status NOT IN ('COMPLETED', 'FAILED')
            OR completed_at IS NOT NULL
            """,
            name="ck_forecast_runs_completion_valid",
        ),

        # Pending and running runs cannot have an end time

        CheckConstraint(
            """
            status NOT IN ('PENDING', 'RUNNING')
            OR completed_at IS NULL
            """,
            name="ck_forecast_runs_unfinished_valid",
        ),

        # Completion time cannot precede start time

        CheckConstraint(
            """
            started_at IS NULL
            OR completed_at IS NULL
            OR completed_at >= started_at
            """,
            name="ck_forecast_runs_valid_timestamps",
        ),

        # Failed runs must contain an error message

        CheckConstraint(
            """
            status <> 'FAILED'
            OR (
                error_message IS NOT NULL
                AND LENGTH(TRIM(error_message)) > 0
            )
            """,
            name="ck_forecast_runs_error_valid",
        ),

        # Indexes

        Index(
            "ix_forecast_runs_org_status",
            "organization_id",
            "status",
        ),

        Index(
            "ix_forecast_runs_org_created_at",
            "organization_id",
            "created_at",
        ),

        Index(
            "ix_forecast_runs_org_model_version",
            "organization_id",
            "model_name",
            "model_version",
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

    model_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    model_version: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    training_cutoff_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    status: Mapped[ForecastRunStatus] = mapped_column(
        SQLAlchemyEnum(
            ForecastRunStatus,
            name="forecast_run_status",
            validate_strings=True,
        ),
        default=ForecastRunStatus.PENDING,
        server_default="PENDING",
        nullable=False,
    )

    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
