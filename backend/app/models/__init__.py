"""Import all ORM models so Base.metadata registers every table."""

from app.models.analysis import Analysis, AnalysisStatus
from app.models.audit_event import AuditEvent
from app.models.business_profile import BusinessProfile
from app.models.clause_diff import ClauseDiff
from app.models.clause_version import ClauseVersion
from app.models.proofgraph_edge import ProofGraphEdge
from app.models.proofgraph_node import ProofGraphNode
from app.models.tender_clause import TenderClause
from app.models.tender_version import TenderVersion
from app.models.compliance_decision import ComplianceDecision
from app.models.contradiction import Contradiction
from app.models.corrigendum import Corrigendum
from app.models.document import Document, DocumentRole
from app.models.document_page import DocumentPage
from app.models.evidence_match import EvidenceRequirementMatch
from app.models.contradiction_review import ContradictionReview
from app.models.experience_certificate import ExperienceCertificate
from app.models.experience_evaluation import ExperienceEvaluation
from app.models.experience_project import ExperienceProject
from app.models.knockout_finding import KnockoutFinding
from app.models.generated_report import GeneratedReport
from app.models.inference_output import RawInferenceOutput
from app.models.prebid_query import PreBidQuery
from app.models.prebid_query_response import PreBidQueryResponseRecord
from app.models.processing_job import JobStatus, ProcessingJob
from app.models.reliability_finding import ReliabilityFinding
from app.models.reliability_validation import ReliabilityValidationRecord
from app.models.supporting_evidence import SupportingEvidence
from app.models.tender_requirement import TenderRequirement
from app.models.user import RefreshToken, User

__all__ = [
    "Analysis",
    "AnalysisStatus",
    "AuditEvent",
    "BusinessProfile",
    "ClauseDiff",
    "ClauseVersion",
    "ProofGraphEdge",
    "ProofGraphNode",
    "TenderClause",
    "TenderVersion",
    "ComplianceDecision",
    "Contradiction",
    "Corrigendum",
    "Document",
    "DocumentPage",
    "DocumentRole",
    "EvidenceRequirementMatch",
    "ContradictionReview",
    "ExperienceCertificate",
    "ExperienceEvaluation",
    "ExperienceProject",
    "KnockoutFinding",
    "GeneratedReport",
    "JobStatus",
    "PreBidQuery",
    "PreBidQueryResponseRecord",
    "ProcessingJob",
    "RawInferenceOutput",
    "RefreshToken",
    "ReliabilityFinding",
    "ReliabilityValidationRecord",
    "SupportingEvidence",
    "TenderRequirement",
    "User",
]
