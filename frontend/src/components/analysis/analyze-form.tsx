import { LoaderCircle, Lock } from "lucide-react";
import { useId, type ClipboardEvent, type FormEvent } from "react";
import { Link, useLocation, useNavigate } from "react-router";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/layout";
import { cn } from "@/lib/cn";
import { useAnalyze } from "@/services/queries";

import { isRestoreDraftState, useAnalysisDraft } from "./draft-context";
import { ImagePicker } from "./image-picker";
import { InlineAlert } from "./inline-alert";
import { LeaveDialog } from "./leave-guard";
import { useLeaveGuard } from "./use-leave-guard";
import { useAnalysisForm } from "./use-analysis-form";
import { MAX_TEXT_LENGTH, validateDraft } from "./validation";

/** Lời nhắc ngắn trước khi gửi. Nội dung phải khớp trang Quyền riêng tư (`pages/privacy-page.tsx`). */
function PrivacyReminder() {
  return (
    <p className="flex items-start gap-2 text-caption text-muted">
      <Lock aria-hidden className="mt-0.5 size-4 shrink-0" />
      <span>
        Thông tin cá nhân trong nội dung bạn gửi được che trước khi lưu. Ảnh gốc nằm trong kho riêng tư, báo cáo được lưu
        30 ngày và nội dung gửi tới mô hình AI ở chế độ không lưu dữ liệu.{" "}
        <Link
          to="/quyen-rieng-tu"
          target="_blank"
          rel="noopener"
          className="font-semibold text-brand-pink underline underline-offset-2"
        >
          Xem chi tiết về quyền riêng tư (mở tab mới)
        </Link>
        .
      </span>
    </p>
  );
}

/** Form nhập bằng chứng: một lần gửi là một report, nhiều ảnh là nhiều evidence của cùng report. */
export function AnalyzeForm() {
  const navigate = useNavigate();
  const location = useLocation();
  const { draft, saveDraft } = useAnalysisDraft();
  // Chỉ khôi phục bản nháp khi đến từ nút "Chỉnh bằng chứng" hoặc "Thử lại". Vào bằng menu thì form trống.
  const form = useAnalysisForm(isRestoreDraftState(location.state) ? draft : null);
  const analyze = useAnalyze();
  const pending = analyze.isPending;
  const { blocker, allowNextNavigation } = useLeaveGuard(pending);

  const textId = useId();
  const counterId = useId();
  const hintId = useId();

  const errors = validateDraft({ text: form.text, imageCount: form.items.length });
  const blocked = Boolean(errors.text ?? errors.form);

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (pending || blocked) return;
    const images = form.items.map((item) => item.file);
    const text = form.text;
    analyze.mutate(
      { text, images },
      {
        onSuccess: ({ report_id }) => {
          saveDraft({ text, images });
          allowNextNavigation();
          navigate(`/phan-tich/${encodeURIComponent(report_id)}`);
        },
      },
    );
  };

  // Dán ảnh chụp màn hình ở bất kỳ ô nào trong form. Nếu clipboard cũng có chữ thì để trình duyệt dán chữ như thường.
  const paste = (event: ClipboardEvent<HTMLFormElement>) => {
    if (pending) return;
    const files = Array.from(event.clipboardData.files);
    if (files.length === 0) return;
    if (!event.clipboardData.getData("text/plain")) event.preventDefault();
    void form.addFiles(files);
  };

  const overLimit = form.text.length > MAX_TEXT_LENGTH;

  return (
    <>
      <form onSubmit={submit} onPaste={paste} noValidate className="space-y-6">
        <fieldset disabled={pending} className="min-w-0 space-y-6">
          <Card className="space-y-3">
            <label htmlFor={textId} className="block text-card font-semibold">
              Nội dung văn bản
            </label>
            <textarea
              id={textId}
              value={form.text}
              onChange={(event) => form.setText(event.target.value)}
              rows={7}
              placeholder="Dán tin nhắn, nội dung cuộc gọi hoặc đoạn mô tả bạn nhận được…"
              aria-invalid={overLimit}
              aria-describedby={counterId}
              className={cn(
                "min-h-40 w-full resize-y rounded-control border bg-white/[0.03] px-4 py-3 text-body text-fg",
                "placeholder:text-subtle focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-pink",
                overLimit ? "border-risk-high" : "border-line-strong",
              )}
            />
            <div id={counterId} className="flex flex-wrap items-center justify-between gap-2 text-caption">
              {errors.text ? (
                <span role="alert" className="text-risk-high">
                  {errors.text}
                </span>
              ) : null}
              <span className={cn("ml-auto tabular-nums", overLimit ? "font-semibold text-risk-high" : "text-subtle")}>
                {form.text.length.toLocaleString("vi-VN")} / {MAX_TEXT_LENGTH.toLocaleString("vi-VN")} ký tự
              </span>
            </div>
          </Card>

          <Card className="space-y-4">
            <div>
              <h2 className="text-card font-semibold">Ảnh chụp màn hình hoặc tin nhắn</h2>
              <p className="mt-1 text-body-sm text-muted">
                Tất cả ảnh được phân tích cùng văn bản như một sự việc. Thứ tự ảnh là thứ tự bạn sắp xếp bên dưới.
              </p>
            </div>
            <ImagePicker
              items={form.items}
              disabled={pending}
              onAdd={(files) => void form.addFiles(files)}
              onRemove={form.remove}
              onMove={form.move}
            />
            {form.messages.length > 0 ? (
              <div
                role="alert"
                className="flex items-start justify-between gap-3 rounded-control border border-risk-high/60 bg-risk-high/10 px-4 py-3 text-body-sm"
              >
                <ul className="list-disc space-y-1 pl-5">
                  {form.messages.map((message) => (
                    <li key={message}>{message}</li>
                  ))}
                </ul>
                <button
                  type="button"
                  onClick={form.dismissMessages}
                  className="shrink-0 rounded-control px-2 py-1 text-caption font-semibold underline underline-offset-2"
                >
                  Đóng
                </button>
              </div>
            ) : null}
            <p aria-live="polite" className="sr-only">
              {form.announcement}
            </p>
          </Card>
        </fieldset>

        <div className="space-y-4">
          <PrivacyReminder />
          {analyze.error ? <InlineAlert>{analyze.error.message}</InlineAlert> : null}
          <div className="flex flex-wrap items-center gap-4">
            <Button type="submit" size="lg" disabled={pending || blocked} aria-describedby={hintId}>
              {pending ? (
                <>
                  <LoaderCircle aria-hidden className="size-5 animate-spin" />
                  Đang gửi…
                </>
              ) : (
                "Phân tích"
              )}
            </Button>
            <p id={hintId} role={pending ? "status" : undefined} className="text-caption text-subtle">
              {pending
                ? "Đang tải nội dung lên. Hãy giữ trang này mở cho tới khi chuyển sang kết quả."
                : (errors.form ?? "Một lần gửi tạo một báo cáo, dù có nhiều ảnh.")}
            </p>
          </div>
        </div>
      </form>
      <LeaveDialog blocker={blocker} phase="uploading" />
    </>
  );
}
