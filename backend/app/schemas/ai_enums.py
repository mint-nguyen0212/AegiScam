"""Enum dùng chung cho DB, API và UI. Định nghĩa một lần ở đây.

Nguồn: .kiro/steering/kiro.md §7. Đổi giá trị chỉ qua PR contract có người kia duyệt.
"""

from enum import StrEnum


class AnalysisStatus(StrEnum):
    KNOWN_CAMPAIGN = "known_campaign"
    KNOWN_CAMPAIGN_VARIANT = "known_campaign_variant"
    NOVEL_CANDIDATE = "novel_candidate"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


class ReportStatus(StrEnum):
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class BlocklistStatus(StrEnum):
    REPORTED = "reported"
    PENDING_VERIFICATION = "pending_verification"
    NO_REPORT_FOUND = "no_report_found"


class EntityType(StrEnum):
    URL = "url"
    DOMAIN = "domain"
    PHONE = "phone"
    BANK_ACCOUNT = "bank_account"


class RiskLevel(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class EvidenceKind(StrEnum):
    TEXT = "text"
    IMAGE = "image"


class ScenarioFamily(StrEnum):
    FAKE_RECRUITMENT = "fake_recruitment"
    BANK_OR_AUTHORITY_IMPERSONATION = "bank_or_authority_impersonation"
    INVESTMENT_SCAM = "investment_scam"
    LOAN_SCAM = "loan_scam"
    ADVANCE_FEE = "advance_fee"
    PHISHING_LINK = "phishing_link"
    OTHER_SCAM = "other_scam"
    NONE_DETECTED = "none_detected"


class CampaignStatus(StrEnum):
    DRAFT = "draft"
    APPROVED = "approved"
    RETIRED = "retired"


class ContributionStatus(StrEnum):
    DECLINED = "declined"
    # MVP: hệ thống đã tiếp nhận đóng góp. Không có nghĩa là đã xác minh hoặc công khai.
    RECEIVED = "received"
    # Post-MVP (quy trình Operator). Chưa dùng trong MVP.
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"


class AudienceGroup(StrEnum):
    STUDENT = "student"
    OFFICE_WORKER = "office_worker"
    ELDERLY = "elderly"
    JOBSEEKER = "jobseeker"
    SMALL_BUSINESS = "small_business"
    OTHER = "other"
