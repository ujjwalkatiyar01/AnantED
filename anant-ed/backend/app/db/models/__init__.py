"""Import every model so Base.metadata sees all 14 tables."""

from app.db.models.asset import LectureAsset
from app.db.models.audit_event import AuditEvent
from app.db.models.chunk import KnowledgeChunk
from app.db.models.enrollment import Enrollment
from app.db.models.formula_record import FormulaRecord
from app.db.models.lecture import Lecture
from app.db.models.moment import LectureMoment
from app.db.models.note import Note
from app.db.models.processing_run import ProcessingRun
from app.db.models.quality_flag import QualityFlag
from app.db.models.question import Question
from app.db.models.sense_decision import SenseDecision
from app.db.models.translation import Translation
from app.db.models.user import User

__all__ = [
    "AuditEvent", "Enrollment", "FormulaRecord", "KnowledgeChunk", "Lecture",
    "LectureAsset", "LectureMoment", "Note", "ProcessingRun", "QualityFlag",
    "Question", "SenseDecision", "Translation", "User",
]
