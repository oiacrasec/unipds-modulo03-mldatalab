"""As regras de integridade são garantidas pelo banco, não apenas pela aplicação."""

import uuid
from collections.abc import Callable

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.analysis.models import AnalysisJob
from app.modules.datasets.models import Dataset
from app.modules.feedback.models import Feedback
from app.modules.persons.models import Person
from app.modules.recommendations.models import Recommendation
from app.modules.training.models import ModelType, TrainedModel, TrainingJob


def assert_violates(session: Session, constraint: str) -> None:
    with pytest.raises(IntegrityError, match=constraint):
        session.flush()


def ordered_pair(make_person: Callable[..., Person]) -> tuple[Person, Person]:
    first, second = make_person(), make_person()
    return (first, second) if first.id < second.id else (second, first)


def test_person_requires_existing_dataset(db_session: Session) -> None:
    db_session.add(
        Person(dataset_id=uuid.uuid4(), source_record_id="rec-1-org", source_entity_id="rec-1")
    )
    assert_violates(db_session, "fk_persons_dataset_id_datasets")


def test_source_record_is_unique_within_a_dataset(
    db_session: Session, make_dataset: Callable[..., Dataset], make_person: Callable[..., Person]
) -> None:
    dataset = make_dataset()
    make_person(dataset_id=dataset.id, source_record_id="rec-0-org")
    db_session.add(
        Person(dataset_id=dataset.id, source_record_id="rec-0-org", source_entity_id="rec-0")
    )
    assert_violates(db_session, "uq_persons_dataset_id_source_record_id")


def test_same_source_record_is_allowed_in_another_dataset(
    make_dataset: Callable[..., Dataset], make_person: Callable[..., Person]
) -> None:
    make_person(dataset_id=make_dataset().id, source_record_id="rec-0-org")
    make_person(dataset_id=make_dataset().id, source_record_id="rec-0-org")


def test_dataset_with_persons_cannot_be_deleted(
    db_session: Session, make_dataset: Callable[..., Dataset], make_person: Callable[..., Person]
) -> None:
    dataset = make_dataset()
    make_person(dataset_id=dataset.id)
    db_session.delete(dataset)
    assert_violates(db_session, "fk_persons_dataset_id_datasets")


def test_job_status_is_restricted(
    db_session: Session, make_dataset: Callable[..., Dataset]
) -> None:
    db_session.add(TrainingJob(dataset_id=make_dataset().id, status="paused"))
    assert_violates(db_session, "ck_training_jobs_status_valid")


def test_job_progress_is_restricted(
    db_session: Session, make_dataset: Callable[..., Dataset]
) -> None:
    db_session.add(TrainingJob(dataset_id=make_dataset().id, progress=101))
    assert_violates(db_session, "ck_training_jobs_progress_range")


def test_only_one_model_can_be_active(
    db_session: Session, make_analysis_job: Callable[..., AnalysisJob]
) -> None:
    first = db_session.get_one(TrainedModel, make_analysis_job().trained_model_id)
    first.is_active = True
    db_session.flush()
    second = db_session.get_one(TrainedModel, make_analysis_job().trained_model_id)
    second.is_active = True
    assert_violates(db_session, "uq_trained_models_single_active")


def test_training_job_has_one_model_per_type(
    db_session: Session, make_analysis_job: Callable[..., AnalysisJob]
) -> None:
    existing = db_session.get_one(TrainedModel, make_analysis_job().trained_model_id)
    db_session.add(
        TrainedModel(
            training_job_id=existing.training_job_id,
            model_type=ModelType.MLP,
            artifact_path="x.keras",
            feature_version="test",
            feature_names=[],
            threshold=0.5,
        )
    )
    assert_violates(db_session, "uq_trained_models_training_job_id_model_type")


def test_recommendation_pair_must_be_canonical(
    db_session: Session,
    make_person: Callable[..., Person],
    make_analysis_job: Callable[..., AnalysisJob],
) -> None:
    smaller, larger = ordered_pair(make_person)
    db_session.add(
        Recommendation(
            analysis_job_id=make_analysis_job().id,
            person_a_id=larger.id,
            person_b_id=smaller.id,
            score=0.9,
            features={},
        )
    )
    assert_violates(db_session, "ck_recommendations_canonical_pair")


def test_recommendation_is_unique_per_analysis(
    db_session: Session,
    make_person: Callable[..., Person],
    make_analysis_job: Callable[..., AnalysisJob],
) -> None:
    person_a, person_b = ordered_pair(make_person)
    analysis_job = make_analysis_job()
    for _ in range(2):
        db_session.add(
            Recommendation(
                analysis_job_id=analysis_job.id,
                person_a_id=person_a.id,
                person_b_id=person_b.id,
                score=0.9,
                features={},
            )
        )
    assert_violates(db_session, "uq_recommendations_analysis_job_id_person_a_id_person_b_id")


def test_recommendation_score_is_a_probability(
    db_session: Session,
    make_person: Callable[..., Person],
    make_analysis_job: Callable[..., AnalysisJob],
) -> None:
    person_a, person_b = ordered_pair(make_person)
    db_session.add(
        Recommendation(
            analysis_job_id=make_analysis_job().id,
            person_a_id=person_a.id,
            person_b_id=person_b.id,
            score=1.5,
            features={},
        )
    )
    assert_violates(db_session, "ck_recommendations_score_range")


def test_feedback_decision_is_restricted(
    db_session: Session,
    make_person: Callable[..., Person],
    make_analysis_job: Callable[..., AnalysisJob],
) -> None:
    person_a, person_b = ordered_pair(make_person)
    recommendation = Recommendation(
        analysis_job_id=make_analysis_job().id,
        person_a_id=person_a.id,
        person_b_id=person_b.id,
        score=0.9,
        features={},
    )
    db_session.add(recommendation)
    db_session.flush()
    db_session.add(Feedback(recommendation_id=recommendation.id, decision="maybe"))
    assert_violates(db_session, "ck_feedbacks_decision_valid")
