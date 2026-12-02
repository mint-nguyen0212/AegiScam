import { TriangleExclamationPoint } from "lucide-react";
import { useEffect, useRef, type KeyboardEvent } from "react";
import type { Blocker } from "react-router";

import { Button } from "@/components/ui/button";

export type LeavePhase = "uploading" | "processing";

const COPY: Record<LeavePhase, { title: string; body: string }> = {
  uploading: {
    title: "Rời trang khi đang gửi?",
    body: "Nội dung và ảnh của bạn đang được tải lên. Nếu rời trang bây giờ, phần chưa lưu xong có thể bị mất và bạn phải gửi lại từ đầu.",
  },
  processing: {
    title: "Rời trang khi đang phân tích?",
    body: "Hệ thống vẫn tiếp tục phân tích sau khi bạn rời đi. Bạn có thể xem lại kết quả bằng đường dẫn của trang này trong thời hạn lưu báo cáo (30 ngày), nên hãy lưu đường dẫn nếu muốn quay lại.",
  },
};

/** Hộp thoại xác nhận của ứng dụng (không dùng `window.confirm`). Escape hoặc "Ở lại" giữ người dùng ở trang. */
export function LeaveDialog({ blocker, phase }: { blocker: Blocker; phase: LeavePhase }) {
  const stayRef = useRef<HTMLButtonElement>(null);
  const leaveRef = useRef<HTMLButtonElement>(null);
  const isOpen = blocker.state === "blocked";

  useEffect(() => {
    if (!isOpen) return;
    const previous = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    stayRef.current?.focus();
    return () => previous?.focus();
  }, [isOpen]);

  if (blocker.state !== "blocked") return null;
  const { title, body } = COPY[phase];

  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    if (event.key === "Escape") {
      event.stopPropagation();
      blocker.reset();
      return;
    }
    // Giữ Tab quay vòng giữa hai nút.
    if (event.key === "Tab") {
      const first = leaveRef.current;
      const last = stayRef.current;
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last?.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first?.focus();
      }
    }
  };

  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-black/70 px-5 backdrop-blur-sm" onKeyDown={onKeyDown}>
      <div
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="leave-dialog-title"
        aria-describedby="leave-dialog-body"
        className="w-full max-w-md rounded-card border border-line-strong bg-surface-raised p-6 shadow-glow"
      >
        <div className="flex items-start gap-3">
          <TriangleExclamationPoint aria-hidden className="mt-0.5 size-6 shrink-0 text-risk-medium" />
          <div>
            <h2 id="leave-dialog-title" className="text-card font-semibold">
              {title}
            </h2>
            <p id="leave-dialog-body" className="mt-2 text-body-sm text-muted">
              {body}
            </p>
          </div>
        </div>
        <div className="mt-6 flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
          <Button ref={leaveRef} variant="secondary" onClick={() => blocker.proceed()}>
            Rời trang
          </Button>
          <Button ref={stayRef} onClick={() => blocker.reset()}>
            Ở lại
          </Button>
        </div>
      </div>
    </div>
  );
}
