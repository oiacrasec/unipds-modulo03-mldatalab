"""Registra todos os models no metadata (usado pelo Alembic e pelos testes)."""

from app.database.base import Base
from app.modules.analysis.models import AnalysisJob
from app.modules.datasets.models import Dataset
from app.modules.feedback.models import Feedback
from app.modules.persons.models import Person
from app.modules.recommendations.models import Recommendation
from app.modules.training.models import TrainedModel, TrainingJob, TrainingMetric

__all__ = [
    "AnalysisJob",
    "Base",
    "Dataset",
    "Feedback",
    "Person",
    "Recommendation",
    "TrainedModel",
    "TrainingJob",
    "TrainingMetric",
]
