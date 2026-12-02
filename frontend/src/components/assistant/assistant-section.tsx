import { ChevronDown, MessageCircle } from "lucide-react";
import { useId, useState } from "react";

import { Disclaimer } from "@/components/feedback/notices";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/layout";
import { cn } from "@/lib/cn";
import type { Schemas } from "@/services/api";

import { ChatPanel } from "./chat-panel";
import { ASSISTANT_HEADING } from "./chat-text";

type ReportResponse = Schemas["ReportResponse"];

/**
 * Mục Trợ lý ở cuối trang kết quả. Không tự mở. Chỉ dùng cho báo cáo `completed` và không phải stub,
 * điều kiện này do nơi gắn mục (`ResultView`) kiểm tra.
 */
export function AssistantSection({ report }: { report: ReportResponse }) {
  const uid = useId();
  const headingId = `${uid}-heading`;
  const panelId = `${uid}-panel`;
  const [open, setOpen] = useState(false);

  return (
    <Card className="space-y-4" aria-labelledby={headingId} role="region">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex min-w-0 items-start gap-3">
          <MessageCircle aria-hidden className="mt-1 size-6 shrink-0 text-brand-pink" />
          <div>
            <h2 id={headingId} className="text-card font-semibold">
              {ASSISTANT_HEADING}
            </h2>
            <p className="mt-1 text-body-sm text-muted">
              Đặt câu hỏi về bằng chứng, dấu hiệu hoặc việc nên làm tiếp theo. Trợ lý trả lời kèm căn cứ lấy từ báo cáo này.
            </p>
          </div>
        </div>
        <Button
          variant="secondary"
          aria-expanded={open}
          aria-controls={panelId}
          onClick={() => setOpen((value) => !value)}
          className="w-full sm:w-auto"
        >
          {open ? "Đóng khung chat" : "Mở khung chat"}
          <ChevronDown aria-hidden className={cn("size-4 transition-transform", open && "rotate-180")} />
        </Button>
      </div>

      {/* Luôn gắn vào cây DOM (chỉ ẩn khi đóng) để đóng rồi mở lại vẫn giữ cuộc trò chuyện trong lần xem này. */}
      <div id={panelId} hidden={!open} className="space-y-4">
        <ChatPanel report={report} />
        <div className="space-y-1">
          <p className="text-caption text-subtle">Cuộc trò chuyện chỉ hiển thị trong lần xem này.</p>
          <Disclaimer>
            Trợ lý chỉ dựa trên kết quả phân tích của báo cáo này và không thay thế việc xác minh của bạn.
          </Disclaimer>
        </div>
      </div>
    </Card>
  );
}
