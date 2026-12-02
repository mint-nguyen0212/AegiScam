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

export const OutbreakMapPage = () => (
  <Placeholder eyebrow="Ổ dịch" title="Bản đồ ổ dịch" feature="bản đồ ổ dịch" task="T-13" />
);
export const KnowledgePage = () => (
  <Placeholder eyebrow="Kiến thức" title="Thư viện kiến thức" feature="thư viện kiến thức" task="T-13" />
);
export const KnowledgeTopicPage = () => (
  <Placeholder eyebrow="Kiến thức" title="Bài hướng dẫn" feature="bài hướng dẫn" task="T-13" />
);
