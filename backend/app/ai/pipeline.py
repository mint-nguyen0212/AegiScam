"""Nhà máy dựng pipeline phân tích (kiro.md §6) và pipeline thật (B-08, B-09).

Teammate gọi `build_pipeline` trong deps. Chế độ `stub` trả StubPipeline. Chế độ `real` trả
RealPipeline: tiền xử lý ảnh, trích xuất bằng mô hình, tra thực thể, đối chiếu campaign đã duyệt,
quyết định, che PII.
"""

import asyncio
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass

from app.ai.decision.config import (
    BLOCKLIST_ABSENCE_LIMITATION,
    BLOCKLIST_HIT_LIMITATION,
    DEFAULT_THRESHOLDS,
    EXTRACTION_FAILED_LIMITATION,
    EXTRACTION_FAILED_REASON,
    LOW_QUALITY_IMAGE_LIMITATION,
    MATCHED_LIMITATION,
    MATCHING_UNAVAILABLE_LIMITATION,
    MIN_TEXT_CHARS,
    MODEL_ASSIST_LIMITATION,
    NO_CONTENT_REASON,
    NOT_MATCHED_LIMITATION,
    SAFETY_RECOMMENDATION,
    SKIPPED_LIMITATION,
    UNREADABLE_IMAGE_LIMITATION,
    Thresholds,
)
from app.ai.decision.rules import Decision, DecisionInput, count_indicators, decide
from app.ai.extraction.extract import extract
from app.ai.extraction.schema import ExtractionOutput
from app.ai.interfaces import AnalysisPipeline, CampaignRepository, EntityLookup, LLMProvider
from app.ai.matching.embedding_text import ReportProfile
from app.ai.matching.matcher import CampaignMatcher, MatchResult
from app.ai.privacy.injection import POSSIBLE_PROMPT_INJECTION, detect_injection
from app.ai.privacy.pii import mask_text, normalize_phone
from app.ai.stub import StubPipeline
from app.ai.vision.preprocess import PreparedImage, prepare_images
from app.schemas.ai_enums import (
    AnalysisStatus,
    BlocklistStatus,
    EntityType,
    EvidenceKind,
    ScenarioFamily,
)
from app.schemas.analysis import (
    AnalysisResult,
    CampaignMatch,
    EvidenceSummary,
    ExtractedEntity,
    ModelInfo,
    ReportInput,
    ResolvedEntity,
    SuspiciousSpan,
)
from app.services.normalizers import EntityFormatError, normalize_bank_account

MAX_RECOMMENDATIONS = 5
EXTRACTION_FAILED_FLAG = "extraction_failed"
DUPLICATE_IMAGE_FLAG = "duplicate_image"
UNREADABLE_IMAGE_FLAG = "unreadable_image"
LOW_QUALITY_IMAGE_FLAG = "low_quality_image"
MATCHING_UNAVAILABLE_FLAG = "matching_unavailable"


@dataclass(frozen=True)
class PipelineTrace:
    """Số liệu quyết định của một lần chạy. Không chứa nội dung gốc. Dùng cho calibrate."""

    decision_input: DecisionInput
    match: MatchResult | None


class RealPipeline:
    """Pipeline thật. Đối chiếu campaign đã duyệt khi có `campaigns`, không có thì chỉ dựa vào
    chỉ báo và thực thể (không bao giờ trả known_campaign* khi không đối chiếu được)."""

    def __init__(
        self,
        *,
        provider: LLMProvider,
        entity_lookup: EntityLookup,
        model_info: ModelInfo,
        campaigns: CampaignRepository | None = None,
        matcher: CampaignMatcher | None = None,
        thresholds: Thresholds = DEFAULT_THRESHOLDS,
    ) -> None:
        self._provider = provider
        self._entity_lookup = entity_lookup
        self._model_info = model_info
        self._matcher = matcher
        self._thresholds = thresholds
        if self._matcher is None and campaigns is not None:
            self._matcher = CampaignMatcher(provider=provider, campaigns=campaigns)

    async def run(self, report: ReportInput) -> AnalysisResult:
        result, _ = await self.run_traced(report)
        return result

    async def run_traced(self, report: ReportInput) -> tuple[AnalysisResult, PipelineTrace]:
        text = _report_text(report)
        has_text = bool(text.strip())
        text_ok = len(text.strip()) >= MIN_TEXT_CHARS

        prepared = await asyncio.to_thread(
            prepare_images,
            [(e.evidence_id, e.data) for e in report.evidences if e.kind == EvidenceKind.IMAGE],
        )
        by_id = {p.evidence_id: p for p in prepared}
        usable = [p for p in prepared if p.jpeg is not None and p.duplicate_of is None]
        skipped = not text_ok and not usable

        output: ExtractionOutput | None = None
        if not skipped:
            images = [(p.evidence_id, p.jpeg) for p in usable if p.jpeg is not None]
            output = await extract(
                self._provider,
                text=text if has_text else None,
                images=images,
            )
        extraction_failed = output is None and not skipped

        # D2: chỉ thực thể `suspect` đi vào tra Blocklist. Thực thể `other` không rời khỏi đây.
        suspects = _suspect_entities(output) if output is not None else []
        resolved = await self._entity_lookup.resolve(suspects) if suspects else []
        suspect_resolved = [r for r in resolved if r.role == "suspect"]
        valid_suspects = sum(1 for r in suspect_resolved if r.valid)
        indicators = (
            count_indicators(output, valid_suspects=valid_suspects) if output is not None else None
        )

        keep = _keep_values(suspects)

        def mask(value: str) -> str:
            return mask_text(value, keep).text

        known_ids = {e.evidence_id for e in report.evidences}
        ocr = {t.evidence_id: t.text or "" for t in output.evidence_texts} if output else {}

        summary = ""
        tactics: list[str] = []
        actions: list[str] = []
        if output is not None:
            summary = mask(output.summary)
            tactics = [mask(t) for t in output.psychological_tactics if t.strip()]
            actions = [mask(a) for a in output.requested_actions if a.strip()]

        profile = (
            ReportProfile(
                scenario=output.scenario_family,
                summary=summary,
                tactics=tuple(tactics),
                actions=tuple(actions),
                has_suspect_entity=valid_suspects > 0,
            )
            if output is not None and output.scenario_family != ScenarioFamily.NONE_DETECTED
            else None
        )
        match = await self._match(profile, suspect_resolved)
        matching_available = match is not None and match.available
        decision_input = DecisionInput(
            skipped=skipped,
            extraction_ok=output is not None,
            scenario=output.scenario_family if output is not None else None,
            confidence=output.confidence if output is not None else 0.0,
            indicators=indicators,
            reported_entity=any(
                r.valid and r.blocklist_status == BlocklistStatus.REPORTED for r in suspect_resolved
            ),
            matching_available=matching_available,
            candidates=match.candidates if match is not None and match.available else (),
        )
        decision = decide(decision_input, self._thresholds)
        matching_unavailable = match is not None and not match.available

        flags = _flags(
            text=text if has_text else None,
            output=output,
            extraction_failed=extraction_failed,
            prepared=prepared,
            matching_unavailable=matching_unavailable,
        )
        limitations = _limitations(
            skipped=skipped,
            extraction_failed=extraction_failed,
            prepared=prepared,
            resolved=suspect_resolved,
            status=decision.status,
            matching_unavailable=matching_unavailable,
            output=output,
            mask=mask,
        )
        summaries = [
            _text_summary(evidence.evidence_id, text, text_ok, mask)
            if evidence.kind == EvidenceKind.TEXT
            else _image_summary(
                evidence.evidence_id,
                by_id.get(evidence.evidence_id),
                ocr,
                extraction_done=output is not None,
                mask=mask,
            )
            for evidence in sorted(report.evidences, key=lambda e: e.order)
        ]

        spans = (
            [
                SuspiciousSpan(
                    evidence_id=span.evidence_id if span.evidence_id in known_ids else None,
                    text=mask(span.text),
                    reason=mask(span.reason),
                )
                for span in output.suspicious_spans
                if span.text.strip()
            ]
            if output is not None
            else []
        )

        if output is not None:
            explanation = f"{decision.reason} {mask(output.explanation)}"
            recommendations = _unique(
                [mask(r) for r in output.recommendations if r.strip()][:MAX_RECOMMENDATIONS]
                + [SAFETY_RECOMMENDATION]
            )
            urgency = mask(output.urgency) if output.urgency else None
            audience = output.target_audience
            confidence = output.confidence
        else:
            summary = NO_CONTENT_REASON if skipped else EXTRACTION_FAILED_REASON
            explanation = decision.reason
            recommendations = [SAFETY_RECOMMENDATION]
            tactics, actions, urgency, audience = [], [], None, None
            confidence = 0.0

        result = AnalysisResult(
            report_id=report.report_id,
            analysis_status=decision.status,
            risk_level=decision.risk,
            scenario_family=decision.scenario,
            summary=summary,
            requested_actions=actions,
            psychological_tactics=tactics,
            urgency=urgency,
            target_audience=audience,
            suspicious_spans=spans,
            entities=suspect_resolved,
            matched_campaigns=_matched_campaigns(decision),
            explanation=explanation,
            recommendations=recommendations,
            limitations=limitations,
            flags=flags,
            confidence=confidence,
            evidence_summaries=summaries,
            model_info=self._model_info,
        )
        return result, PipelineTrace(decision_input=decision_input, match=match)

    async def _match(
        self,
        profile: ReportProfile | None,
        suspects: Sequence[ResolvedEntity],
    ) -> MatchResult | None:
        if profile is None or self._matcher is None:
            return None
        return await self._matcher.match(profile, suspects)


def _matched_campaigns(decision: Decision) -> list[CampaignMatch]:
    matched = decision.matched
    if matched is None:
        return []
    return [
        CampaignMatch(
            campaign_id=matched.campaign_id,
            title=matched.title,
            similarity=matched.similarity,
            match_basis=list(matched.basis),
            shared_points=list(matched.shared_points),
            different_points=list(matched.different_points),
        )
    ]


def _report_text(report: ReportInput) -> str:
    if report.text is not None:
        return report.text
    return "\n".join(e.text for e in report.evidences if e.kind == EvidenceKind.TEXT and e.text)


def _suspect_entities(output: ExtractionOutput) -> list[ExtractedEntity]:
    seen: set[tuple[EntityType, str]] = set()
    result: list[ExtractedEntity] = []
    for entity in output.entities:
        value = entity.value.strip()
        key = (entity.type, value)
        if entity.role != "suspect" or not value or key in seen:
            continue
        seen.add(key)
        result.append(entity)
    return result


def _bank_or_empty(value: str) -> str:
    try:
        return normalize_bank_account(value)
    except EntityFormatError:
        return ""


def _keep_values(suspects: Iterable[ExtractedEntity]) -> frozenset[str]:
    """Giá trị đã chuẩn hóa của thực thể `suspect` hợp lệ. Các giá trị này không bị che."""
    keep: set[str] = set()
    for entity in suspects:
        if entity.type == EntityType.PHONE:
            value = normalize_phone(entity.value)
        elif entity.type == EntityType.BANK_ACCOUNT:
            value = _bank_or_empty(entity.value)
        else:
            continue
        if value:
            keep.add(value)
    return frozenset(keep)


def _unique(items: Sequence[str]) -> list[str]:
    return list(dict.fromkeys(items))


def _flags(
    *,
    text: str | None,
    output: ExtractionOutput | None,
    extraction_failed: bool,
    prepared: Sequence[PreparedImage],
    matching_unavailable: bool,
) -> list[str]:
    flags: list[str] = []
    if text is not None and detect_injection(text):
        flags.append(POSSIBLE_PROMPT_INJECTION)
    if output is not None:
        ocr_texts = [t.text for t in output.evidence_texts if t.text]
        if any(detect_injection(ocr) for ocr in ocr_texts):
            flags.append(POSSIBLE_PROMPT_INJECTION)
    if extraction_failed:
        flags.append(EXTRACTION_FAILED_FLAG)
    if matching_unavailable:
        flags.append(MATCHING_UNAVAILABLE_FLAG)
    for image in prepared:
        if image.duplicate_of is not None:
            flags.append(DUPLICATE_IMAGE_FLAG)
        elif image.quality == "unreadable":
            flags.append(UNREADABLE_IMAGE_FLAG)
        elif image.quality == "low":
            flags.append(LOW_QUALITY_IMAGE_FLAG)
    return _unique(flags)


def _limitations(
    *,
    skipped: bool,
    extraction_failed: bool,
    prepared: Sequence[PreparedImage],
    resolved: Sequence[ResolvedEntity],
    status: AnalysisStatus,
    matching_unavailable: bool,
    output: ExtractionOutput | None,
    mask: Callable[[str], str],
) -> list[str]:
    items: list[str] = [MODEL_ASSIST_LIMITATION]
    if skipped:
        items.append(SKIPPED_LIMITATION)
    if extraction_failed:
        items.append(EXTRACTION_FAILED_LIMITATION)
    unreadable = sum(1 for p in prepared if p.quality == "unreadable")
    if unreadable:
        items.append(UNREADABLE_IMAGE_LIMITATION.format(count=unreadable))
    if any(p.quality == "low" and p.duplicate_of is None for p in prepared):
        items.append(LOW_QUALITY_IMAGE_LIMITATION)
    if any(r.valid and r.blocklist_status == BlocklistStatus.NO_REPORT_FOUND for r in resolved):
        items.append(BLOCKLIST_ABSENCE_LIMITATION)
    if any(r.blocklist_status == BlocklistStatus.REPORTED for r in resolved):
        items.append(BLOCKLIST_HIT_LIMITATION)
    if matching_unavailable:
        items.append(MATCHING_UNAVAILABLE_LIMITATION)
    elif status == AnalysisStatus.NOVEL_CANDIDATE:
        items.append(NOT_MATCHED_LIMITATION)
    if status in (AnalysisStatus.KNOWN_CAMPAIGN, AnalysisStatus.KNOWN_CAMPAIGN_VARIANT):
        items.append(MATCHED_LIMITATION)
    if output is not None:
        items.extend(mask(item) for item in output.limitations if item.strip())
    return _unique(items)


def _text_summary(
    evidence_id: str, text: str, text_ok: bool, mask: Callable[[str], str]
) -> EvidenceSummary:
    has_text = bool(text.strip())
    return EvidenceSummary(
        evidence_id=evidence_id,
        extracted_text_masked=mask(text) if has_text else None,
        quality="good" if text_ok else "low",
    )


def _image_summary(
    evidence_id: str,
    image: PreparedImage | None,
    ocr: dict[str, str],
    *,
    extraction_done: bool,
    mask: Callable[[str], str],
) -> EvidenceSummary:
    # `quality` là kết quả tiền xử lý ảnh (mờ, hỏng). Chữ đọc được chỉ điền vào
    # `extracted_text_masked`, nên ảnh không có chữ vẫn có quality tốt.
    if image is None:
        return EvidenceSummary(
            evidence_id=evidence_id, extracted_text_masked=None, quality="unreadable"
        )
    if not extraction_done or image.quality == "unreadable":
        return EvidenceSummary(
            evidence_id=evidence_id, extracted_text_masked=None, quality=image.quality
        )
    # Ảnh trùng dùng chữ đọc được của bản gốc, vì bản gốc là ảnh đã được gửi đi.
    read = ocr.get(image.duplicate_of or image.evidence_id, "").strip()
    return EvidenceSummary(
        evidence_id=evidence_id,
        extracted_text_masked=mask(read) if read else None,
        quality=image.quality,
    )


def build_pipeline(
    *,
    mode: str,
    entity_lookup: EntityLookup | None = None,
    campaigns: CampaignRepository | None = None,
    provider: LLMProvider | None = None,
    model_info: ModelInfo | None = None,
) -> AnalysisPipeline:
    """Trả pipeline theo `mode`: `stub` cho StubPipeline, `real` cho RealPipeline.

    Chế độ `stub` bỏ qua các tham số còn lại. Chế độ `real` bắt buộc có `provider`,
    `entity_lookup` và `model_info`. Thiếu thì ném ValueError, không bao giờ trả StubPipeline
    thay thế (kiro.md §4 mục 13).
    """
    if mode == "stub":
        return StubPipeline()
    if mode == "real":
        if provider is None or entity_lookup is None or model_info is None:
            raise ValueError("chế độ real cần provider, entity_lookup và model_info")
        return RealPipeline(
            provider=provider,
            entity_lookup=entity_lookup,
            model_info=model_info,
            campaigns=campaigns,
        )
    raise ValueError(f"mode không hợp lệ: {mode!r} (chỉ nhận 'stub' hoặc 'real')")
