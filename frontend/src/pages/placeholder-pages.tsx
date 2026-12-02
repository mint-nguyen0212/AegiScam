import { ComingSoonState } from "@/components/feedback/states";
import { PageHeader } from "@/components/ui/layout";

/**
 * Route đã khai báo nhưng màn hình chưa làm (hiện chỉ còn bản đồ ổ dịch, T-13). Chỉ hiện "Đang phát triển"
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
