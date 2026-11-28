"""Initial schema: profiles, documents, reports, observations.

Revision ID: 0001
Revises:
Create Date: 2026-11-28
"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "profiles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("sex", sa.String(1)),
        sa.Column("birth_year", sa.Integer()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "documents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("filename", sa.String(500), nullable=False),
        sa.Column("stored_path", sa.String(500), nullable=False),
        sa.Column("size", sa.Integer(), nullable=False),
        sa.Column("content_type", sa.String(100), nullable=False),
        sa.Column("uploaded_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_documents_sha256", "documents", ["sha256"], unique=True)
    op.create_table(
        "reports",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "profile_id", sa.Integer(), sa.ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("document_id", sa.Integer(), sa.ForeignKey("documents.id", ondelete="SET NULL")),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("collected_on", sa.Date()),
        sa.Column("requested_on", sa.Date()),
        sa.Column("reported_on", sa.Date()),
        sa.Column("lab", sa.String(200)),
        sa.Column("ordering_physician", sa.String(200)),
        sa.Column("locale", sa.String(20)),
        sa.Column("extractor", sa.String(50)),
        sa.Column("extractor_score", sa.Float()),
        sa.Column("parser_version", sa.String(20)),
        sa.Column("schema_version", sa.String(20)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("confirmed_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_reports_profile_id", "reports", ["profile_id"])
    op.create_index("ix_reports_collected_on", "reports", ["collected_on"])
    op.create_table(
        "observations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("report_id", sa.Integer(), sa.ForeignKey("reports.id", ondelete="CASCADE"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("analyte_id", sa.String(100)),
        sa.Column("loinc", sa.String(20)),
        sa.Column("display_name", sa.String(300), nullable=False),
        sa.Column("value", sa.Float()),
        sa.Column("value_text", sa.String(200), nullable=False),
        sa.Column("comparator", sa.String(2)),
        sa.Column("unit", sa.String(50)),
        sa.Column("ref_low", sa.Float()),
        sa.Column("ref_high", sa.Float()),
        sa.Column("ref_text", sa.String(200)),
        sa.Column("flag", sa.String(4)),
        sa.Column("panel", sa.String(200)),
        sa.Column("group_name", sa.String(200)),
        sa.Column("notes", sa.Text()),
        sa.Column("raw_name", sa.String(300), nullable=False),
        sa.Column("raw_value", sa.String(200), nullable=False),
        sa.Column("raw_unit", sa.String(50)),
        sa.Column("raw_range", sa.String(200)),
        sa.Column("raw_flag", sa.String(20)),
        sa.Column("page", sa.Integer()),
        sa.Column("bbox", sa.JSON()),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("issues", sa.JSON(), nullable=False),
        sa.Column("edited", sa.Boolean(), nullable=False),
    )
    op.create_index("ix_observations_report_id", "observations", ["report_id"])
    op.create_index("ix_observations_analyte_id", "observations", ["analyte_id"])


def downgrade() -> None:
    op.drop_table("observations")
    op.drop_table("reports")
    op.drop_index("ix_documents_sha256", "documents")
    op.drop_table("documents")
    op.drop_table("profiles")
