import { ShieldCheck } from "lucide-react";
import type { ReactNode } from "react";

import { AssistantSection } from "@/components/assistant/assistant-section";
import { ContributeSection } from "@/components/contribute/contribute-section";
import { Disclaimer, StubBanner } from "@/components/feedback/notices";
import { RiskBadge } from "@/components/feedback/badges";
import { Card } from "@/components/ui/layout";
import type { Schemas } from "@/services/api";

import { RESULT_SUMMARY_ID } from "./anchors";
import { CampaignSection } from "./campaign-section";
import { EditDraftLink } from "./edit-draft-link";
import { EntitySection } from "./entity-section";
import { EvidenceGallery } from "./evidence-gallery";
import { isNoScamDetected, SCENARIO_LABEL, type AnalysisStatus } from "./labels";
import { AnalysisStatusBadge } from "./status-badge";
import { SuspiciousEvidence } from "./suspicious-evidence";

type ReportResponse = Schemas["ReportResponse"];

const STATUS_HINT: Partial<Record<AnalysisStatus, string>> = {
  known_campaign_variant: "Nội dung giống một chiến dịch đã biết nhưng có điểm khác. Xem phần so sánh bên dưới.",
  novel_candidate:
    "Đây chỉ là ứng viên cần xem xét. Hệ thống chưa công khai và chưa xác nhận đây là một chiến dịch lừa đảo.",
};

const dateFormat = new Intl.DateTimeFormat("vi-VN", {
  dateStyle: "short",
  timeStyle: "short",
  timeZone: "Asia/Ho_Chi_Minh",
});

function BulletSection({ title, items, children }: { title: string; items: readonly string[]; children?: ReactNode }) {
  if (items.length === 0 && !children) return null;
  return (
    <div>
      <h3 className="text-body-sm font-semibold">{title}</h3>
      {items.length > 0 ? (
        <ul className="mt-2 list-disc space-y-1 pl-5 text-body-sm text-muted">
          {items.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      ) : null}
      {children}
    </div>
  );
}

function NoScamNotice() {
  return (
    <div role="note" className="flex items-start gap-3 rounded-card border border-risk-low/60 bg-risk-low/10 p-5">
      <ShieldCheck aria-hidden className="mt-0.5 size-6 shrink-0 text-risk-low" />
      <div>
        <h2 className="text-card font-semibold">Không thấy dấu hiệu lừa đảo rõ ràng</h2>
        <p className="mt-1 text-body-sm text-muted">
          Hệ thống chỉ đánh giá nội dung bạn đã gửi và không thấy dấu hiệu lừa đảo rõ ràng trong đó. Đây không phải xác nhận
          an toàn. Nếu có người yêu cầu tiền, mã OTP hoặc thông tin cá nhân, hãy xác minh qua kênh chính thức trước khi làm theo.
        </p>
      </div>
    </div>
  );
}

function StringListCard({ title, items }: { title: string; items: readonly string[] }) {
  if (items.length === 0) return null;
  return (
    <Card className="space-y-2">
      <h2 className="text-card font-semibold">{title}</h2>
      <ul className="list-disc space-y-1.5 pl-5 text-body-sm">
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </Card>
  );
}

/** Kết quả đầy đủ của một report đã `completed`. Chỉ dùng văn bản đã che từ server, không dùng bản nháp. */
export function ResultView({ report, onRefresh }: { report: ReportResponse; onRefresh?: () => void }) {
  const result = report.result;
  if (!result) return null;

  const noScam = isNoScamDetected(result);
  const actions = result.requested_actions ?? [];
  const tactics = result.psychological_tactics ?? [];
  const created = new Date(report.created_at);
  // T-12: Trợ lý và Đóng góp chỉ có nghĩa với kết quả thật. Kết quả mô phỏng (stub) không có nút giả.
  const showFollowUp = report.status === "completed" && result.model_info.is_stub === false;

  return (
    <>
    <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_320px]">
      <div className="min-w-0 space-y-6">
        <StubBanner isStub={result.model_info.is_stub} />

        <Card id={RESULT_SUMMARY_ID} className="scroll-mt-24 space-y-4">
          <div className="flex flex-wrap items-center gap-2">
            <AnalysisStatusBadge status={result.analysis_status} />
            <RiskBadge level={result.risk_level} />
          </div>
          {!noScam ? (
            <p className="text-caption font-semibold text-subtle">Kịch bản: {SCENARIO_LABEL[result.scenario_family]}</p>
          ) : null}
          <p className="text-card leading-8 font-semibold">{result.summary}</p>
          {STATUS_HINT[result.analysis_status] ? (
            <p className="text-body-sm text-muted">{STATUS_HINT[result.analysis_status]}</p>
          ) : null}
          {Number.isNaN(created.getTime()) ? null : (
            <p className="text-caption text-subtle">Gửi lúc {dateFormat.format(created)} (giờ Việt Nam)</p>
          )}
        </Card>

        {noScam ? <NoScamNotice /> : null}

        {actions.length > 0 || tactics.length > 0 || result.urgency ? (
          <Card className="space-y-4">
            <h2 className="text-card font-semibold">Nội dung này đang làm gì</h2>
            <BulletSection title="Hành động bị yêu cầu" items={actions} />
            <BulletSection title="Thủ thuật tâm lý" items={tactics}>
              {result.urgency ? (
                <p className="mt-2 text-body-sm text-muted">
                  <span className="font-semibold text-fg">Mức khẩn cấp được tạo ra:</span> {result.urgency}
                </p>
              ) : null}
            </BulletSection>
          </Card>
        ) : null}

        <SuspiciousEvidence report={report} spans={result.suspicious_spans ?? []} />
        <EntitySection entities={result.entities ?? []} />
        <CampaignSection campaigns={result.matched_campaigns ?? []} />

        <Card className="space-y-2">
          <h2 className="text-card font-semibold">Giải thích</h2>
          <p className="text-body-sm leading-7 text-muted">{result.explanation}</p>
        </Card>

        <StringListCard title="Bạn nên làm gì" items={result.recommendations ?? []} />
        <StringListCard title="Giới hạn của kết quả này" items={result.limitations ?? []} />

        <Disclaimer />
      </div>

      <aside aria-label="Bằng chứng đã gửi và thao tác" className="min-w-0 space-y-6 lg:sticky lg:top-24 lg:self-start">
        <EvidenceGallery evidences={report.evidences ?? []} onRefresh={onRefresh} />
        <Card className="space-y-3 p-5">
          <p className="text-body-sm text-muted">
            Thiếu ảnh hoặc muốn thêm nội dung? Bạn có thể chỉnh lại và phân tích lại. Kết quả mới là một báo cáo mới.
          </p>
          <EditDraftLink variant="secondary" className="h-auto min-h-10 w-full py-2 text-center whitespace-normal">
            Chỉnh bằng chứng và phân tích lại
          </EditDraftLink>
          <p className="text-caption text-subtle">
            Báo cáo được lưu 30 ngày. Chỉ chia sẻ đường dẫn của trang này với người bạn tin tưởng.
          </p>
        </Card>
      </aside>
    </div>
    {showFollowUp ? (
      <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_320px]">
        <div className="min-w-0 space-y-6">
          <AssistantSection key={report.report_id} report={report} />
          <ContributeSection key={`contribute-${report.report_id}`} reportId={report.report_id} />
        </div>
      </div>
    ) : null}
    </>
  );
}
