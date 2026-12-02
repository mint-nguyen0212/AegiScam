/**
 * Bộ lọc danh sách Ổ dịch nằm trên query string (`?period=&scenario=&group=&page=`) để làm mới và chia sẻ được.
 * Giá trị không hợp lệ trên URL bị bỏ qua và về mặc định, không báo lỗi.
 */
import type { OutbreakListQuery } from "@/services/queries";
import {
  AUDIENCE_OPTIONS,
  DEFAULT_PERIOD,
  PERIOD_OPTIONS,
  SCENARIO_OPTIONS,
  type AudienceGroup,
  type OutbreakPeriod,
  type ScenarioFamily,
} from "./labels";

export const PAGE_SIZE = 12;

export interface OutbreakFilters {
  period: OutbreakPeriod;
  scenario: ScenarioFamily | null;
  group: AudienceGroup | null;
  page: number;
}

function pick<T extends string>(value: string | null, allowed: readonly T[]): T | null {
  return allowed.find((item) => item === value) ?? null;
}

export function parseFilters(params: URLSearchParams): OutbreakFilters {
  const period =
    pick(
      params.get("period"),
      PERIOD_OPTIONS.map((item) => item.value),
    ) ?? DEFAULT_PERIOD;
  const rawPage = params.get("page");
  const page = rawPage !== null && /^[0-9]{1,6}$/.test(rawPage) ? Number(rawPage) : 1;
  return {
    period,
    scenario: pick(params.get("scenario"), SCENARIO_OPTIONS),
    group: pick(params.get("group"), AUDIENCE_OPTIONS),
    page: Math.max(1, page),
  };
}

/** Chuỗi query gọn: bỏ giá trị mặc định (30 ngày, không lọc, trang 1). Trả `""` hoặc `"?a=b"`. */
export function filtersToSearch(filters: OutbreakFilters): string {
  const params = new URLSearchParams();
  if (filters.period !== DEFAULT_PERIOD) params.set("period", filters.period);
  if (filters.scenario) params.set("scenario", filters.scenario);
  if (filters.group) params.set("group", filters.group);
  if (filters.page > 1) params.set("page", String(filters.page));
  const text = params.toString();
  return text ? `?${text}` : "";
}

/** Tham số gửi tới `GET /api/outbreaks`. `period` luôn gửi rõ để khoảng thời gian không phụ thuộc mặc định của server. */
export function filtersToQuery(filters: OutbreakFilters): OutbreakListQuery {
  return {
    period: filters.period,
    scenario: filters.scenario,
    group: filters.group,
    page: filters.page,
    page_size: PAGE_SIZE,
  };
}

export function hasActiveFilters(filters: OutbreakFilters): boolean {
  return filters.period !== DEFAULT_PERIOD || filters.scenario !== null || filters.group !== null;
}

/**
 * Chuẩn hóa chuỗi query nhận từ `location.state` (đường quay lại từ trang chi tiết): đọc qua
 * `parseFilters` rồi dựng lại, nên không bao giờ đưa giá trị lạ vào liên kết.
 */
export function sanitizeSearch(raw: unknown): string {
  if (typeof raw !== "string") return "";
  return filtersToSearch(parseFilters(new URLSearchParams(raw)));
}
