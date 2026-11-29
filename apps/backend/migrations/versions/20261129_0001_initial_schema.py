"""initial schema: tabelas do MVP e extensões vector e pg_trgm

Revision ID: 0001
Revises:
Create Date: 2026-11-29 00:58:30.574573
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # pgvector (banco vetorial, usado a partir da Fase 03) e trigramas para busca por trecho do nome.
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")

    op.create_table(
        "datasets",
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("source", sa.String(length=100), nullable=False),
        sa.Column("version", sa.String(length=50), nullable=False),
        sa.Column("record_count", sa.Integer(), nullable=False),
        sa.Column("known_link_count", sa.Integer(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "known_link_count >= 0", name=op.f("ck_datasets_known_link_count_non_negative")
        ),
        sa.CheckConstraint("record_count >= 0", name=op.f("ck_datasets_record_count_non_negative")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_datasets")),
        sa.UniqueConstraint("name", "version", name=op.f("uq_datasets_name_version")),
    )
    op.create_table(
        "persons",
        sa.Column("dataset_id", sa.Uuid(), nullable=False),
        sa.Column("source_record_id", sa.String(length=100), nullable=False),
        sa.Column("source_entity_id", sa.String(length=100), nullable=False),
        sa.Column("given_name", sa.String(length=255), nullable=True),
        sa.Column("surname", sa.String(length=255), nullable=True),
        sa.Column("street_number", sa.String(length=50), nullable=True),
        sa.Column("address_1", sa.String(length=255), nullable=True),
        sa.Column("address_2", sa.String(length=255), nullable=True),
        sa.Column("suburb", sa.String(length=255), nullable=True),
        sa.Column("postcode", sa.String(length=20), nullable=True),
        sa.Column("state", sa.String(length=50), nullable=True),
        sa.Column("date_of_birth", sa.String(length=20), nullable=True),
        sa.Column("soc_sec_id", sa.String(length=50), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["dataset_id"],
            ["datasets.id"],
            name=op.f("fk_persons_dataset_id_datasets"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_persons")),
        sa.UniqueConstraint(
            "dataset_id", "source_record_id", name=op.f("uq_persons_dataset_id_source_record_id")
        ),
    )
    op.create_index(
        op.f("ix_persons_dataset_id_source_entity_id"),
        "persons",
        ["dataset_id", "source_entity_id"],
        unique=False,
    )
    op.create_index(
        "ix_persons_given_name_trgm",
        "persons",
        ["given_name"],
        unique=False,
        postgresql_using="gin",
        postgresql_ops={"given_name": "gin_trgm_ops"},
    )
    op.create_index(
        op.f("ix_persons_surname_given_name_id"),
        "persons",
        ["surname", "given_name", "id"],
        unique=False,
    )
    op.create_index(
        "ix_persons_surname_trgm",
        "persons",
        ["surname"],
        unique=False,
        postgresql_using="gin",
        postgresql_ops={"surname": "gin_trgm_ops"},
    )
    op.create_table(
        "training_jobs",
        sa.Column("dataset_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=20), server_default="pending", nullable=False),
        sa.Column("progress", sa.SmallInteger(), server_default="0", nullable=False),
        sa.Column(
            "parameters",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("celery_task_id", sa.String(length=255), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'running', 'completed', 'failed')",
            name=op.f("ck_training_jobs_status_valid"),
        ),
        sa.CheckConstraint(
            "finished_at IS NULL OR started_at IS NULL OR finished_at >= started_at",
            name=op.f("ck_training_jobs_finished_after_started"),
        ),
        sa.CheckConstraint(
            "progress BETWEEN 0 AND 100", name=op.f("ck_training_jobs_progress_range")
        ),
        sa.ForeignKeyConstraint(
            ["dataset_id"],
            ["datasets.id"],
            name=op.f("fk_training_jobs_dataset_id_datasets"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_training_jobs")),
    )
    op.create_index(
        op.f("ix_training_jobs_created_at"), "training_jobs", ["created_at"], unique=False
    )
    op.create_index(
        op.f("ix_training_jobs_dataset_id"), "training_jobs", ["dataset_id"], unique=False
    )
    op.create_table(
        "trained_models",
        sa.Column("training_job_id", sa.Uuid(), nullable=False),
        sa.Column("model_type", sa.String(length=30), nullable=False),
        sa.Column("artifact_path", sa.String(length=500), nullable=False),
        sa.Column("feature_version", sa.String(length=50), nullable=False),
        sa.Column("feature_names", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("threshold", sa.Double(), nullable=False),
        sa.Column(
            "parameters",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "model_type IN ('logistic_regression', 'mlp')",
            name=op.f("ck_trained_models_model_type_valid"),
        ),
        sa.CheckConstraint(
            "threshold BETWEEN 0 AND 1", name=op.f("ck_trained_models_threshold_range")
        ),
        sa.ForeignKeyConstraint(
            ["training_job_id"],
            ["training_jobs.id"],
            name=op.f("fk_trained_models_training_job_id_training_jobs"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_trained_models")),
        sa.UniqueConstraint(
            "training_job_id",
            "model_type",
            name=op.f("uq_trained_models_training_job_id_model_type"),
        ),
    )
    op.create_index(
        "uq_trained_models_single_active",
        "trained_models",
        ["is_active"],
        unique=True,
        postgresql_where=sa.text("is_active"),
    )
    op.create_table(
        "analysis_jobs",
        sa.Column("trained_model_id", sa.Uuid(), nullable=False),
        sa.Column("dataset_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=20), server_default="pending", nullable=False),
        sa.Column("progress", sa.SmallInteger(), server_default="0", nullable=False),
        sa.Column(
            "parameters",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("candidate_pairs_count", sa.Integer(), nullable=True),
        sa.Column("recommendations_count", sa.Integer(), nullable=True),
        sa.Column("celery_task_id", sa.String(length=255), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'running', 'completed', 'failed')",
            name=op.f("ck_analysis_jobs_status_valid"),
        ),
        sa.CheckConstraint(
            "candidate_pairs_count IS NULL OR candidate_pairs_count >= 0",
            name=op.f("ck_analysis_jobs_candidate_pairs_count_non_negative"),
        ),
        sa.CheckConstraint(
            "finished_at IS NULL OR started_at IS NULL OR finished_at >= started_at",
            name=op.f("ck_analysis_jobs_finished_after_started"),
        ),
        sa.CheckConstraint(
            "progress BETWEEN 0 AND 100", name=op.f("ck_analysis_jobs_progress_range")
        ),
        sa.CheckConstraint(
            "recommendations_count IS NULL OR recommendations_count >= 0",
            name=op.f("ck_analysis_jobs_recommendations_count_non_negative"),
        ),
        sa.ForeignKeyConstraint(
            ["dataset_id"],
            ["datasets.id"],
            name=op.f("fk_analysis_jobs_dataset_id_datasets"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["trained_model_id"],
            ["trained_models.id"],
            name=op.f("fk_analysis_jobs_trained_model_id_trained_models"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_analysis_jobs")),
    )
    op.create_index(
        op.f("ix_analysis_jobs_created_at"), "analysis_jobs", ["created_at"], unique=False
    )
    op.create_index(
        op.f("ix_analysis_jobs_dataset_id"), "analysis_jobs", ["dataset_id"], unique=False
    )
    op.create_index(
        op.f("ix_analysis_jobs_trained_model_id"),
        "analysis_jobs",
        ["trained_model_id"],
        unique=False,
    )
    op.create_table(
        "training_metrics",
        sa.Column("trained_model_id", sa.Uuid(), nullable=False),
        sa.Column("split", sa.String(length=20), nullable=False),
        sa.Column("precision", sa.Double(), nullable=False),
        sa.Column("recall", sa.Double(), nullable=False),
        sa.Column("f1", sa.Double(), nullable=False),
        sa.Column("pr_auc", sa.Double(), nullable=False),
        sa.Column("tp", sa.Integer(), nullable=False),
        sa.Column("fp", sa.Integer(), nullable=False),
        sa.Column("tn", sa.Integer(), nullable=False),
        sa.Column("fn", sa.Integer(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "split IN ('validation', 'test')", name=op.f("ck_training_metrics_split_valid")
        ),
        sa.CheckConstraint(
            "precision BETWEEN 0 AND 1 AND recall BETWEEN 0 AND 1 AND f1 BETWEEN 0 AND 1 AND pr_auc BETWEEN 0 AND 1",
            name=op.f("ck_training_metrics_scores_range"),
        ),
        sa.CheckConstraint(
            "tp >= 0 AND fp >= 0 AND tn >= 0 AND fn >= 0",
            name=op.f("ck_training_metrics_confusion_matrix_non_negative"),
        ),
        sa.ForeignKeyConstraint(
            ["trained_model_id"],
            ["trained_models.id"],
            name=op.f("fk_training_metrics_trained_model_id_trained_models"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_training_metrics")),
        sa.UniqueConstraint(
            "trained_model_id", "split", name=op.f("uq_training_metrics_trained_model_id_split")
        ),
    )
    op.create_table(
        "recommendations",
        sa.Column("analysis_job_id", sa.Uuid(), nullable=False),
        sa.Column("person_a_id", sa.Uuid(), nullable=False),
        sa.Column("person_b_id", sa.Uuid(), nullable=False),
        sa.Column("score", sa.Double(), nullable=False),
        sa.Column("features", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("review_status", sa.String(length=20), server_default="pending", nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "review_status IN ('pending', 'confirmed', 'dismissed')",
            name=op.f("ck_recommendations_review_status_valid"),
        ),
        sa.CheckConstraint(
            "person_a_id < person_b_id", name=op.f("ck_recommendations_canonical_pair")
        ),
        sa.CheckConstraint("score BETWEEN 0 AND 1", name=op.f("ck_recommendations_score_range")),
        sa.ForeignKeyConstraint(
            ["analysis_job_id"],
            ["analysis_jobs.id"],
            name=op.f("fk_recommendations_analysis_job_id_analysis_jobs"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["person_a_id"],
            ["persons.id"],
            name=op.f("fk_recommendations_person_a_id_persons"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["person_b_id"],
            ["persons.id"],
            name=op.f("fk_recommendations_person_b_id_persons"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_recommendations")),
        sa.UniqueConstraint(
            "analysis_job_id",
            "person_a_id",
            "person_b_id",
            name=op.f("uq_recommendations_analysis_job_id_person_a_id_person_b_id"),
        ),
    )
    op.create_index(
        op.f("ix_recommendations_person_a_id"), "recommendations", ["person_a_id"], unique=False
    )
    op.create_index(
        op.f("ix_recommendations_person_b_id"), "recommendations", ["person_b_id"], unique=False
    )
    op.create_table(
        "feedbacks",
        sa.Column("recommendation_id", sa.Uuid(), nullable=False),
        sa.Column("decision", sa.String(length=20), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("reviewer", sa.String(length=100), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "decision IN ('confirmed', 'dismissed')", name=op.f("ck_feedbacks_decision_valid")
        ),
        sa.ForeignKeyConstraint(
            ["recommendation_id"],
            ["recommendations.id"],
            name=op.f("fk_feedbacks_recommendation_id_recommendations"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_feedbacks")),
    )
    op.create_index(
        op.f("ix_feedbacks_recommendation_id_created_at"),
        "feedbacks",
        ["recommendation_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_feedbacks_recommendation_id_created_at"), table_name="feedbacks")
    op.drop_table("feedbacks")
    op.drop_index(op.f("ix_recommendations_person_b_id"), table_name="recommendations")
    op.drop_index(op.f("ix_recommendations_person_a_id"), table_name="recommendations")
    op.drop_table("recommendations")
    op.drop_table("training_metrics")
    op.drop_index(op.f("ix_analysis_jobs_trained_model_id"), table_name="analysis_jobs")
    op.drop_index(op.f("ix_analysis_jobs_dataset_id"), table_name="analysis_jobs")
    op.drop_index(op.f("ix_analysis_jobs_created_at"), table_name="analysis_jobs")
    op.drop_table("analysis_jobs")
    op.drop_index(
        "uq_trained_models_single_active",
        table_name="trained_models",
        postgresql_where=sa.text("is_active"),
    )
    op.drop_table("trained_models")
    op.drop_index(op.f("ix_training_jobs_dataset_id"), table_name="training_jobs")
    op.drop_index(op.f("ix_training_jobs_created_at"), table_name="training_jobs")
    op.drop_table("training_jobs")
    op.drop_index(
        "ix_persons_surname_trgm",
        table_name="persons",
        postgresql_using="gin",
        postgresql_ops={"surname": "gin_trgm_ops"},
    )
    op.drop_index(op.f("ix_persons_surname_given_name_id"), table_name="persons")
    op.drop_index(
        "ix_persons_given_name_trgm",
        table_name="persons",
        postgresql_using="gin",
        postgresql_ops={"given_name": "gin_trgm_ops"},
    )
    op.drop_index(op.f("ix_persons_dataset_id_source_entity_id"), table_name="persons")
    op.drop_table("persons")
    op.drop_table("datasets")
    # As extensões ficam: podem ser usadas por outros objetos do banco.
