import { ComingSoonState } from "@/components/feedback/states";
import { PageHeader } from "@/components/ui/layout";

/**
 * Route đã khai báo nhưng màn hình chưa làm (T-08, T-09, T-11, T-13). Chỉ hiện "Đang phát triển"
 * tại route đó, không có dữ liệu giả và không có nút dẫn tới tính năng chưa có (T-07 mục 3).
 */
function Placeholder({ eyebrow, title, feature, task }: { eyebrow: string; title: string; feature: string; task: string }) {
  return (
    <div className="space-y-10">
      <PageHeader eyebrow={eyebrow} title={title} />
      <ComingSoonState feature={feature} task={task} />
    </div>
  );
}

export const AnalyzePage = () => (
  <Placeholder eyebrow="Phân tích" title="Phân tích bằng chứng" feature="nhập bằng chứng" task="T-08" />
);
export const ReportPage = () => (
  <Placeholder eyebrow="Phân tích" title="Kết quả phân tích" feature="kết quả phân tích" task="T-08" />
);
export const LookupPage = () => (
  <Placeholder eyebrow="Tra cứu" title="Tra cứu Blocklist" feature="tra cứu Blocklist" task="T-09" />
);
export const OutbreaksPage = () => (
  <Placeholder eyebrow="Ổ dịch" title="Ổ dịch lừa đảo" feature="danh sách ổ dịch" task="T-11" />
);
export const CampaignPage = () => (
  <Placeholder eyebrow="Ổ dịch" title="Chi tiết chiến dịch" feature="chi tiết chiến dịch" task="T-11" />
);
export const OutbreakMapPage = () => (
  <Placeholder eyebrow="Ổ dịch" title="Bản đồ ổ dịch" feature="bản đồ ổ dịch" task="T-13" />
);
export const KnowledgePage = () => (
  <Placeholder eyebrow="Kiến thức" title="Thư viện kiến thức" feature="thư viện kiến thức" task="T-13" />
);
export const KnowledgeTopicPage = () => (
  <Placeholder eyebrow="Kiến thức" title="Bài hướng dẫn" feature="bài hướng dẫn" task="T-13" />
);
