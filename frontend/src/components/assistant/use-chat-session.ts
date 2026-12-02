import { useCallback, useRef, useState } from "react";

import { ApiError, type Schemas } from "@/services/api";
import { useAssistantChat } from "@/services/queries";

import { describeChatError, type ChatErrorView } from "./chat-errors";
import { stripReferenceMarkers } from "./chat-text";

export type ChatCitation = Schemas["ChatCitation"];

export interface ChatMessageView {
  id: number;
  role: "user" | "assistant";
  text: string;
  citations: readonly ChatCitation[];
  /** Chỉ có nghĩa với tin của trợ lý. */
  isGrounded: boolean;
}

/** Độ dài tối đa của một tin nhắn, theo `ChatRequest.message` ở backend (`max_length=1000`). */
export const CHAT_MESSAGE_MAX_LENGTH = 1000;

/**
 * Phiên hỏi đáp của một báo cáo, giữ hoàn toàn trong bộ nhớ của component (không dùng localStorage hay
 * sessionStorage). Tải lại trang thì lịch sử trên màn hình mất; backend vẫn lưu nhưng không có endpoint đọc lại.
 * Component cha phải đặt `key={reportId}` để mỗi báo cáo có phiên riêng.
 */
export function useChatSession(reportId: string) {
  const { mutateAsync, isPending } = useAssistantChat();
  const [messages, setMessages] = useState<ChatMessageView[]>([]);
  const [error, setError] = useState<ChatErrorView | null>(null);

  const sessionIdRef = useRef<string | null>(null);
  /** Tin nhắn vừa gửi chưa được trả lời, để "Thử lại" gửi lại đúng nội dung đó. */
  const unsentRef = useRef<string | null>(null);
  const busyRef = useRef(false);
  const nextIdRef = useRef(1);

  const push = useCallback((message: Omit<ChatMessageView, "id">) => {
    const id = nextIdRef.current++;
    setMessages((previous) => [...previous, { ...message, id }]);
  }, []);

  const request = useCallback(
    async (text: string) => {
      busyRef.current = true;
      setError(null);
      try {
        const response = await mutateAsync({
          report_id: reportId,
          message: text,
          ...(sessionIdRef.current ? { session_id: sessionIdRef.current } : {}),
        });
        sessionIdRef.current = response.session_id;
        unsentRef.current = null;
        push({
          role: "assistant",
          text: stripReferenceMarkers(response.reply),
          citations: response.citations ?? [],
          isGrounded: response.is_grounded,
        });
      } catch (caught) {
        const apiError =
          caught instanceof ApiError ? caught : new ApiError("network_error", "Không gửi được tin nhắn. Thử lại sau.", 0);
        const view = describeChatError(apiError);
        // Phiên thuộc báo cáo khác: bỏ session_id để lần gửi lại mở phiên mới.
        if (view.kind === "session_reset") sessionIdRef.current = null;
        if (!view.canRetry) unsentRef.current = null;
        setError(view);
      } finally {
        busyRef.current = false;
      }
    },
    [mutateAsync, push, reportId],
  );

  /** Gửi tin nhắn mới. Trả `false` nếu bị bỏ qua (rỗng, quá dài hoặc đang chờ trả lời). */
  const send = useCallback(
    (raw: string): boolean => {
      const text = raw.trim();
      if (!text || text.length > CHAT_MESSAGE_MAX_LENGTH || busyRef.current) return false;
      push({ role: "user", text, citations: [], isGrounded: true });
      unsentRef.current = text;
      void request(text);
      return true;
    },
    [push, request],
  );

  const retry = useCallback(() => {
    const text = unsentRef.current;
    if (text && !busyRef.current) void request(text);
  }, [request]);

  return { messages, error, isPending, send, retry };
}
