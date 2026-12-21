import { LoaderCircle, RotateCcw, SendHorizontal, TriangleExclamationPoint } from "lucide-react";
import { useEffect, useId, useRef, useState, type KeyboardEvent } from "react";
import Markdown from "react-markdown";

import { InlineAlert } from "@/components/analysis/inline-alert";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/cn";
import type { Schemas } from "@/services/api";

import { NOT_GROUNDED_WARNING, SUGGESTED_QUESTIONS } from "./chat-text";
import { CitationList } from "./citation-list";
import { CHAT_MESSAGE_MAX_LENGTH, useChatSession, type ChatMessageView } from "./use-chat-session";

type ReportResponse = Schemas["ReportResponse"];

function MessageItem({ message, report }: { message: ChatMessageView; report: ReportResponse }) {
  if (message.role === "user") {
    return (
      <li className="flex justify-end">
        <div className="max-w-[85%] rounded-card border border-brand-pink/40 bg-brand-pink/15 px-4 py-3 text-body-sm">
          <span className="sr-only">Bạn: </span>
          <p className="break-words whitespace-pre-wrap">{message.text}</p>
        </div>
      </li>
    );
  }
  return (
    <li className="flex justify-start">
      <div className="max-w-[92%] min-w-0 rounded-card border border-line bg-surface-raised/70 px-4 py-3 text-body-sm">
        <span className="sr-only">Trợ lý: </span>
        <div className="space-y-2 leading-7 [overflow-wrap:anywhere] [&_ol]:list-decimal [&_ul]:list-disc [&_ol]:pl-5 [&_ul]:pl-5 [&_p]:whitespace-pre-line">
          {/* Keep model output inert. Only the validated citation cards can create links. */}
          <Markdown
            allowedElements={["p", "strong", "em", "ol", "ul", "li", "code", "br"]}
            unwrapDisallowed
          >
            {message.text}
          </Markdown>
        </div>
        {message.isGrounded ? null : (
          <div
            role="note"
            className="mt-3 flex items-start gap-2 rounded-control border border-risk-medium/60 bg-risk-medium/10 px-3 py-2 text-caption text-fg"
          >
            <TriangleExclamationPoint aria-hidden className="mt-0.5 size-4 shrink-0 text-risk-medium" />
            <p>{NOT_GROUNDED_WARNING}</p>
          </div>
        )}
        <CitationList citations={message.citations} report={report} />
      </div>
    </li>
  );
}

/** Khung chat của Trợ lý hỏi đáp về MỘT báo cáo. Đặt `key={reportId}` ở nơi dùng để mỗi báo cáo có phiên riêng. */
export function ChatPanel({ report }: { report: ReportResponse }) {
  const uid = useId();
  const inputId = `${uid}-input`;
  const countId = `${uid}-count`;
  const { messages, error, isPending, send, retry } = useChatSession(report.report_id);
  const [draft, setDraft] = useState("");
  const logRef = useRef<HTMLDivElement>(null);

  // Cuộn trong khung chat (không cuộn cả trang) tới tin mới nhất.
  useEffect(() => {
    const log = logRef.current;
    if (log) log.scrollTop = log.scrollHeight;
  }, [messages.length, isPending, error]);

  const canSend = draft.trim().length > 0 && !isPending;

  function submit(text: string) {
    if (send(text)) setDraft("");
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing) return;
    event.preventDefault();
    if (canSend) submit(draft);
  }

  return (
    <div className="space-y-4">
      <div
        ref={logRef}
        role="log"
        aria-live="polite"
        aria-label="Cuộc trò chuyện với trợ lý"
        className="max-h-[28rem] min-h-24 overflow-y-auto rounded-control border border-line bg-canvas/40 p-3 sm:p-4"
      >
        {messages.length === 0 && !isPending ? (
          <p className="text-body-sm text-subtle">
            Chưa có câu hỏi nào. Chọn một gợi ý bên dưới hoặc tự đặt câu hỏi về kết quả phân tích này.
          </p>
        ) : (
          <ul className="space-y-3">
            {messages.map((message) => (
              <MessageItem key={message.id} message={message} report={report} />
            ))}
            {isPending ? (
              <li className="flex justify-start">
                <p role="status" className="flex items-center gap-2 px-1 text-body-sm text-muted">
                  <LoaderCircle aria-hidden className="size-4 animate-spin text-brand-pink" />
                  Trợ lý đang trả lời…
                </p>
              </li>
            ) : null}
          </ul>
        )}
      </div>

      {error ? (
        <InlineAlert>
          <p>{error.message}</p>
          {error.canRetry ? (
            <Button variant="secondary" className="mt-3 h-9" onClick={retry} disabled={isPending}>
              <RotateCcw aria-hidden className="size-4" />
              {error.kind === "session_reset" ? "Gửi lại" : "Thử lại"}
            </Button>
          ) : null}
        </InlineAlert>
      ) : null}

      {messages.length === 0 ? (
        <div className="flex flex-wrap gap-2" role="group" aria-label="Câu hỏi gợi ý">
          {SUGGESTED_QUESTIONS.map((question) => (
            <Button
              key={question}
              variant="secondary"
              disabled={isPending}
              className="h-auto min-h-10 py-2 text-left whitespace-normal"
              onClick={() => submit(question)}
            >
              {question}
            </Button>
          ))}
        </div>
      ) : null}

      <form
        className="space-y-2"
        onSubmit={(event) => {
          event.preventDefault();
          if (canSend) submit(draft);
        }}
      >
        <label htmlFor={inputId} className="block text-body-sm font-semibold">
          Câu hỏi của bạn
        </label>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
          <textarea
            id={inputId}
            value={draft}
            rows={2}
            maxLength={CHAT_MESSAGE_MAX_LENGTH}
            onChange={(event) => setDraft(event.target.value)}
            onKeyDown={handleKeyDown}
            aria-describedby={countId}
            placeholder="Ví dụ: Tại sao tin nhắn này bị coi là đáng ngờ?"
            className={cn(
              "min-h-[3.5rem] w-full resize-y rounded-control border border-line-strong bg-surface px-4 py-3",
              "text-body-sm text-fg placeholder:text-subtle focus-visible:outline-2 focus-visible:outline-offset-2",
            )}
          />
          <Button type="submit" size="lg" disabled={!canSend} className="sm:w-auto">
            <SendHorizontal aria-hidden className="size-5" />
            Gửi
          </Button>
        </div>
        <p id={countId} className="text-caption text-subtle">
          Enter để gửi, Shift+Enter để xuống dòng. {draft.length}/{CHAT_MESSAGE_MAX_LENGTH} ký tự.
        </p>
      </form>
    </div>
  );
}
