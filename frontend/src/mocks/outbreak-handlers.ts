/**
 * Handler MSW cho Ổ dịch (T-11), chỉ dùng trong dev và test. Đứng trước các handler tĩnh trong
 * `handlers.ts` nên được ưu tiên.
 *
 * Tập mẫu gồm 40 campaign sinh từ ví dụ contract `outbreak_list.json` (hai mục đầu là hai ví dụ đó) và
 * `outbreak_campaign_detail.json`. Mọi mục đều `is_sample=true`. Một số mục `count_hidden=true`
 * (`report_count=null`) để thử trạng thái ngưỡng k ≥ 5.
 *
 * Ngày `last_seen` tính lùi từ lúc nạp module (`SAMPLE_NOW`): mục thứ i cách đây `i * 2,5 + 0,5` ngày, nên
 * 7 ngày có 3 mục (i = 0..2), 30 ngày có 12 mục (i = 0..11), 90 ngày có 36 mục (i = 0..35), tất cả là 40.
 * Các mốc lẻ nửa ngày tránh lệch biên khi so với thời điểm gọi.
 *
 * Hành vi bám backend: `period` mặc định 30d, lọc theo `last_seen`, sắp xếp `last_seen` giảm dần,
 * `page_size` tối đa 100, tham số sai trả 422 `validation_error`, id lạ trả 404 `not_found` (D11).
 */
import { http, HttpResponse } from "msw";

import errorNotFound from "@examples/error_not_found.json";
import errorValidation from "@examples/error_validation_error.json";
import outbreakDetail from "@examples/outbreak_campaign_detail.json";
import outbreakList from "@examples/outbreak_list.json";

import { SCENARIO_LABEL, SCENARIO_OPTIONS, AUDIENCE_OPTIONS } from "@/components/outbreaks/labels";
import type { CampaignDetail, OutbreakPage } from "@/services/queries";

type ListItem = OutbreakPage["items"][number];

const api = (path: string) => `*${path}`;

const DAY_MS = 24 * 60 * 60 * 1000;
const SAMPLE_NOW = Date.now();
export const SAMPLE_COUNT = 40;
const PERIOD_DAYS: Record<string, number | null> = { "7d": 7, "30d": 30, "90d": 90, all: null };

function buildSamples(): ListItem[] {
  const templates = outbreakList.items as unknown as ListItem[];
  return Array.from({ length: SAMPLE_COUNT }, (_, index): ListItem => {
    const lastSeen = new Date(SAMPLE_NOW - (index * 2.5 + 0.5) * DAY_MS);
    const firstSeen = new Date(lastSeen.getTime() - (14 + (index % 7)) * DAY_MS);
    const scenario = SCENARIO_OPTIONS[index % SCENARIO_OPTIONS.length] ?? "other_scam";
    const hidden = index % 5 === 1;
    const template = templates[index];
    const base: ListItem = {
      id: `mau-${String(index + 1).padStart(2, "0")}`,
      title: `${SCENARIO_LABEL[scenario]}, đợt ${index + 1} (dữ liệu mẫu)`,
      scenario_family: scenario,
      status: "approved",
      first_seen: firstSeen.toISOString(),
      last_seen: lastSeen.toISOString(),
      report_count: hidden ? null : 5 + index * 3,
      count_hidden: hidden,
      audience_groups: [
        AUDIENCE_OPTIONS[index % AUDIENCE_OPTIONS.length] ?? "other",
        AUDIENCE_OPTIONS[(index + 2) % AUDIENCE_OPTIONS.length] ?? "other",
      ],
      is_sample: true,
    };
    // Hai mục đầu giữ id, tiêu đề, nhóm đối tượng và độ ẩn số đếm của ví dụ contract.
    return template
      ? {
          ...base,
          id: template.id,
          title: template.title,
          report_count: template.report_count,
          count_hidden: template.count_hidden,
          audience_groups: template.audience_groups,
        }
      : base;
  });
}

/** Tập mẫu đã sắp xếp theo `last_seen` giảm dần (đúng thứ tự backend trả). */
export const outbreakSamples: readonly ListItem[] = buildSamples();

function toDetail(item: ListItem, index: number): CampaignDetail {
  const template = outbreakDetail as unknown as CampaignDetail;
  const [firstEvent, secondEvent] = template.timeline ?? [];
  return {
    ...template,
    ...item,
    timeline: [
      { date: item.first_seen.slice(0, 10), event: firstEvent?.event ?? "Bắt đầu ghi nhận báo cáo" },
      { date: item.last_seen.slice(0, 10), event: secondEvent?.event ?? "Lượt báo cáo gần nhất" },
    ],
    // Mục chẵn có biến thể, mục lẻ không, để thử cả hai trạng thái.
    variants: index % 2 === 0 ? template.variants : [],
  };
}

function validationError(field: string) {
  return HttpResponse.json({ error: { ...errorValidation.error, details: { field } } }, { status: 422 });
}

function parsePositiveInt(raw: string | null, fallback: number, max: number): number | null {
  if (raw === null) return fallback;
  if (!/^[0-9]+$/.test(raw)) return null;
  const value = Number(raw);
  return value >= 1 && value <= max ? value : null;
}

export const outbreakHandlers = [
  http.get(api("/api/outbreaks"), ({ request }) => {
    const params = new URL(request.url).searchParams;
    const period = params.get("period") ?? "30d";
    if (!(period in PERIOD_DAYS)) return validationError("period");
    const scenario = params.get("scenario");
    if (scenario !== null && !(SCENARIO_OPTIONS as readonly string[]).includes(scenario)) {
      return validationError("scenario");
    }
    const group = params.get("group");
    if (group !== null && !(AUDIENCE_OPTIONS as readonly string[]).includes(group)) {
      return validationError("group");
    }
    const page = parsePositiveInt(params.get("page"), 1, Number.MAX_SAFE_INTEGER);
    if (page === null) return validationError("page");
    const pageSize = parsePositiveInt(params.get("page_size"), 20, 100);
    if (pageSize === null) return validationError("page_size");

    const days = PERIOD_DAYS[period];
    const cutoff = days === null || days === undefined ? null : Date.now() - days * DAY_MS;
    const matching = outbreakSamples.filter(
      (item) =>
        (cutoff === null || new Date(item.last_seen).getTime() >= cutoff) &&
        (scenario === null || item.scenario_family === scenario) &&
        (group === null || (item.audience_groups ?? []).some((value) => value === group)),
    );
    const start = (page - 1) * pageSize;
    return HttpResponse.json({
      items: matching.slice(start, start + pageSize),
      total: matching.length,
      page,
      page_size: pageSize,
    });
  }),

  http.get(api("/api/outbreaks/campaigns/:campaignId"), ({ params }) => {
    const index = outbreakSamples.findIndex((item) => item.id === params.campaignId);
    const item = outbreakSamples[index];
    if (!item) return HttpResponse.json(errorNotFound, { status: 404 });
    return HttpResponse.json(toDetail(item, index));
  }),
];
