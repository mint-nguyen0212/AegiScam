import { AnalyzeForm } from "@/components/analysis/analyze-form";
import { PageHeader } from "@/components/ui/layout";

/** `/phan-tich`: nhập văn bản và nhiều ảnh của cùng một sự việc để phân tích (T-08). Không cần đăng nhập. */
export function AnalyzePage() {
  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow="Phân tích"
        title="Phân tích bằng chứng"
        description="Dán tin nhắn và thêm ảnh chụp màn hình của cùng một sự việc. Hệ thống phân tích tất cả cùng nhau và cho bạn một kết quả."
      />
      <div className="max-w-3xl">
        <AnalyzeForm />
      </div>
    </div>
  );
}
