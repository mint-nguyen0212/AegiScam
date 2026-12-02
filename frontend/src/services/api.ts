/**
 * Wrapper `fetch` cho backend AegiScam.
 *
 * - Base URL lấy từ `VITE_API_BASE_URL`. Để trống thì gọi cùng origin (MSW trong dev).
 * - Lỗi trả về theo D11 `{error: {code, message, details}}` được chuyển thành `ApiError`.
 * - Lỗi mạng hoặc body không đúng D11 cũng thành `ApiError` với mã `network_error` hoặc
 *   `unexpected_response`, để UI luôn có `message` tiếng Việt.
 */
import type { components } from "@/types/api";

export type Schemas = components["schemas"];

export class ApiError extends Error {
  readonly code: string;
  readonly status: number;
  readonly details: Record<string, unknown> | null;

  constructor(code: string, message: string, status: number, details: Record<string, unknown> | null = null) {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.status = status;
    this.details = details;
  }
}

const NETWORK_MESSAGE = "Không kết nối được máy chủ. Kiểm tra mạng rồi thử lại.";
const UNEXPECTED_MESSAGE = "Máy chủ trả về phản hồi không hợp lệ. Vui lòng thử lại sau.";

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

/** Đọc body lỗi D11. Trả `ApiError` kể cả khi body không đúng định dạng. */
export function parseApiError(status: number, body: unknown): ApiError {
  if (isRecord(body) && isRecord(body.error)) {
    const { code, message, details } = body.error;
    if (typeof code === "string" && typeof message === "string") {
      return new ApiError(code, message, status, isRecord(details) ? details : null);
    }
  }
  return new ApiError("unexpected_response", UNEXPECTED_MESSAGE, status);
}

export function apiBaseUrl(): string {
  const raw = import.meta.env.VITE_API_BASE_URL;
  return typeof raw === "string" ? raw.replace(/\/+$/, "") : "";
}

type Query = Record<string, string | number | boolean | null | undefined>;

export function buildUrl(path: string, query?: Query): string {
  const url = `${apiBaseUrl()}${path}`;
  if (!query) return url;
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(query)) {
    if (value !== undefined && value !== null && value !== "") params.set(key, String(value));
  }
  const search = params.toString();
  return search ? `${url}?${search}` : url;
}

interface RequestOptions {
  method?: "GET" | "POST";
  query?: Query;
  json?: unknown;
  body?: FormData;
  signal?: AbortSignal;
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", query, json, body, signal } = options;
  const headers: Record<string, string> = { Accept: "application/json" };
  let payload: BodyInit | undefined = body;
  if (json !== undefined) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(json);
  }

  let response: Response;
  try {
    response = await fetch(buildUrl(path, query), { method, headers, body: payload, signal });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new ApiError("network_error", NETWORK_MESSAGE, 0);
  }

  const text = await response.text();
  let data: unknown = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = null;
    }
  }

  if (!response.ok) throw parseApiError(response.status, data);
  if (data === null) throw new ApiError("unexpected_response", UNEXPECTED_MESSAGE, response.status);
  return data as T;
}

/** Form multipart cho `POST /api/reports/analyze`: `text?` và `images[]` theo đúng thứ tự gửi. */
export function buildAnalyzeForm(input: { text?: string | null; images?: readonly File[] }): FormData {
  const form = new FormData();
  const text = input.text?.trim();
  if (text) form.append("text", text);
  for (const image of input.images ?? []) form.append("images", image, image.name);
  return form;
}
