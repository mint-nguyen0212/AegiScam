import { ArrowRight, BookOpen, Radar, ScanSearch, Search } from "lucide-react";
import type { ReactNode } from "react";
import { Link } from "react-router";

import { Disclaimer } from "@/components/feedback/notices";
import { Card, PageHeader } from "@/components/ui/layout";
import { cn } from "@/lib/cn";
import { useHealth } from "@/services/queries";

const AREAS: Array<{ to: string; title: string; body: string; icon: ReactNode }> = [
  {
    to: "/phan-tich",
    title: "Phân tích",
    body: "Gửi văn bản hoặc tối đa 6 ảnh của cùng một sự việc để AI nhận diện dấu hiệu lừa đảo.",
    icon: <ScanSearch aria-hidden className="size-5" />,
  },
  {
    to: "/tra-cuu",
    title: "Tra cứu",
    body: "Kiểm tra số điện thoại, số tài khoản hoặc đường dẫn trong Blocklist. Không dùng AI.",
    icon: <Search aria-hidden className="size-5" />,
  },
  {
    to: "/o-dich",
    title: "Ổ dịch",
    body: "Danh sách chiến dịch lừa đảo đã duyệt, kèm diễn biến và dấu hiệu nhận biết.",
    icon: <Radar aria-hidden className="size-5" />,
  },
  {
    to: "/kien-thuc",
    title: "Kiến thức",
    body: "Bài hướng dẫn nhận biết và xử lý theo từng kịch bản lừa đảo.",
    icon: <BookOpen aria-hidden className="size-5" />,
  },
];

function SystemStatus() {
  const health = useHealth();
  let tone = "bg-subtle";
  let text = "Đang kiểm tra kết nối máy chủ…";
  if (health.isError) {
    tone = "bg-risk-high";
    text = "Chưa kết nối được máy chủ. Các chức năng phân tích và tra cứu tạm thời không dùng được.";
  } else if (health.data) {
    if (health.data.status !== "ok") {
      tone = "bg-risk-medium";
      text = "Máy chủ đang gặp sự cố với cơ sở dữ liệu. Một số chức năng có thể không dùng được.";
    } else if (health.data.ai_mode === "stub") {
      tone = "bg-risk-medium";
      text = "Hệ thống đang chạy chế độ mô phỏng. Kết quả phân tích là dữ liệu mẫu, có nhãn riêng.";
    } else {
      tone = "bg-risk-low";
      text = "Hệ thống hoạt động bình thường.";
    }
  }
  return (
    <p role="status" className="flex items-center gap-3 text-body-sm text-muted">
      <span aria-hidden className={cn("size-2.5 shrink-0 rounded-full", tone)} />
      {text}
    </p>
  );
}

export function OverviewPage() {
  return (
    <div className="space-y-10">
      <PageHeader
        eyebrow="Tổng quan"
        title="Bạn muốn kiểm tra gì?"
        description="Chọn một khu vực. Mỗi lần gửi bằng chứng là một báo cáo riêng và không cần đăng nhập."
      />
      <SystemStatus />
      <ul className="grid gap-5 sm:grid-cols-2">
        {AREAS.map((area) => (
          <li key={area.to}>
            <Link to={area.to} className="group block h-full rounded-card focus-visible:outline-offset-4">
              <Card className="flex h-full flex-col transition-colors group-hover:border-brand-pink/60">
                <div className="flex items-center justify-between">
                  <div className="grid size-10 place-items-center rounded-control bg-brand-purple/50 text-brand-pink">
                    {area.icon}
                  </div>
                  <ArrowRight
                    aria-hidden
                    className="size-5 text-subtle transition-transform group-hover:translate-x-1 group-hover:text-fg"
                  />
                </div>
                <h2 className="mt-5 text-card font-semibold">{area.title}</h2>
                <p className="mt-2 text-body-sm text-muted">{area.body}</p>
              </Card>
            </Link>
          </li>
        ))}
      </ul>
      <Disclaimer />
    </div>
  );
}
