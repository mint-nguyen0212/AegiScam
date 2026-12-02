import { LoaderCircle } from "lucide-react";
import type { ReactNode } from "react";
import { useParams } from "react-router";

import { EditDraftLink } from "@/components/analysis/edit-draft-link";
import { EvidenceGallery } from "@/components/analysis/evidence-gallery";
import {
  FAILED_REPORT_FALLBACK,
  FAILED_REPORT_MESSAGE,
} from "@/components/analysis/labels";
import { LeaveDialog } from "@/components/analysis/leave-guard";
import { ResultView } from "@/components/analysis/result-view";
import { useLeaveGuard } from "@/components/analysis/use-leave-guard";
import { ErrorState, LoadingState } from "@/components/feedback/states";
import { Button, ButtonLink } from "@/components/ui/button";
import { Card, PageHeader } from "@/components/ui/layout";
import { useReportPolling } from "@/hooks/useReportPolling";
import type { ReportResponse } from "@/services/queries";

function ProcessingView({ report, onRefresh }: { report: ReportResponse; onRefresh: () => void }) {
  return (
    <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_320px]">
      <Card className="space-y-5">
        <div role="status" className="flex items-start gap-3">
          <LoaderCircle aria-hidden className="mt-0.5 size-6 shrink-0 animate-spin text-brand-pink" />
          <div>
            <h2 className="text-card font-semibold">Đang phân tích bằng chứng của bạn</h2>
            <p className="mt-1 text-body-sm text-muted">
              Hệ thống đang đọc nội dung, đối chiếu với các chiến dịch đã ghi nhận và tra Blocklist. Việc này có thể mất tới
              90 giây. Trang sẽ tự cập nhật khi có kết quả.
            </p>
          </div>
        </div>
        <div aria-hidden className="space-y-3">
          <div className="h-5 w-2/3 animate-pulse rounded bg-white/[0.08]" />
          <div className="h-4 w-full animate-pulse rounded bg-white/[0.06]" />
          <div className="h-4 w-5/6 animate-pulse rounded bg-white/[0.06]" />
          <div className="h-20 w-full animate-pulse rounded-control bg-white/[0.05]" />
        </div>
        <p className="text-caption text-subtle">
          Bạn có thể lưu đường dẫn của trang này để xem lại kết quả sau. Báo cáo được lưu 30 ngày.
        </p>
      </Card>
      <aside aria-label="Bằng chứng đã gửi" className="min-w-0">
        <EvidenceGallery evidences={report.evidences ?? []} onRefresh={onRefresh} />
      </aside>
    </div>
  );
}

/** `/phan-tich/:reportId`: theo dõi báo cáo cho tới khi xong rồi hiển thị kết quả (T-08). */
export function ReportPage() {
  const { reportId } = useParams();
  const polling = useReportPolling(reportId);
  const { query, timedOut } = polling;
  const report = query.data;
  const { blocker } = useLeaveGuard(polling.isWaiting);

  let body: ReactNode;
  if (report === undefined && query.isError) {
    const notFound = query.error.code === "report_not_found";
    body = (
      <ErrorState
        title={notFound ? "Không tìm thấy báo cáo" : "Không mở được báo cáo"}
        description={
          notFound
            ? "Đường dẫn chưa đúng hoặc báo cáo đã hết thời hạn lưu 30 ngày."
            : query.error.message
        }
        onRetry={notFound ? undefined : () => void query.refetch()}
        action={
          notFound ? (
            <ButtonLink to="/phan-tich" variant="secondary">
              Phân tích nội dung mới
            </ButtonLink>
          ) : undefined
        }
      />
    );
  } else if (report === undefined) {
    body = <LoadingState title="Đang tải báo cáo…" />;
  } else if (report.status === "processing") {
    body = timedOut ? (
      <ErrorState
        title="Phân tích đang mất nhiều thời gian hơn dự kiến"
        description="Đã chờ hơn 2 phút mà chưa có kết quả. Báo cáo vẫn có thể hoàn tất sau. Bạn có thể kiểm tra lại, hoặc chỉnh bằng chứng và gửi lại."
        action={
          <>
            <Button onClick={polling.resume}>Kiểm tra lại</Button>
            <EditDraftLink variant="secondary">Chỉnh bằng chứng và gửi lại</EditDraftLink>
          </>
        }
      />
    ) : (
      <ProcessingView report={report} onRefresh={() => void query.refetch()} />
    );
  } else if (report.status === "failed") {
    const code = report.error?.code ?? "";
    body = (
      <ErrorState
        title="Không phân tích được"
        description={FAILED_REPORT_MESSAGE[code] ?? report.error?.message ?? FAILED_REPORT_FALLBACK}
        action={<EditDraftLink>Thử lại</EditDraftLink>}
      />
    );
  } else if (report.result) {
    body = <ResultView report={report} onRefresh={() => void query.refetch()} />;
  } else {
    body = (
      <ErrorState
        title="Báo cáo thiếu kết quả"
        description="Máy chủ báo đã xong nhưng không trả kết quả. Vui lòng thử lại sau."
        onRetry={() => void query.refetch()}
      />
    );
  }

  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow="Phân tích"
        title="Kết quả phân tích"
        description="AI hỗ trợ nhận diện dấu hiệu lừa đảo từ bằng chứng bạn gửi. Kết quả giúp bạn quyết định, không thay thế việc tự xác minh."
      />
      {body}
      <LeaveDialog blocker={blocker} phase="processing" />
    </div>
  );
}
