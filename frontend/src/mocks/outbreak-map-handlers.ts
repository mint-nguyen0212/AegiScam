/**
 * Handler MSW cho bản đồ Ổ dịch (T-13F), chỉ dùng trong dev và test. Đứng trước các handler tĩnh trong
 * `handlers.ts`.
 *
 * Bám đúng contract (`docs/contracts/platform.md`, D12):
 * - `/api/outbreaks/map` luôn trả đủ 34 tỉnh/thành. Ô dưới ngưỡng 5 người báo cáo khác nhau có
 *   `count_hidden=true` và `reporter_count=null`.
 * - `/api/outbreaks/regions/{code}`: khi `count_hidden` thì `reporter_count`, `report_total`,
 *   `last_reported_on` đều null. Tỉnh hoặc chiến dịch lạ trả 404, tham số sai trả 422 (D11).
 * - Mọi bản ghi là dữ liệu mẫu (`is_sample=true`, D9).
 *
 * Số liệu sinh xác định từ (chiến dịch, tỉnh, kỳ) bằng hàm băm, nên cùng tham số luôn ra cùng kết quả và
 * số liệu của bản đồ khớp với số liệu của thẻ chi tiết. Riêng chiến dịch và hai tỉnh trong ví dụ contract
 * (`outbreak_map.json`, `outbreak_region_stats*.json`) giữ đúng số của ví dụ ở kỳ 30 ngày.
 */
import { http, HttpResponse } from "msw";

import errorNotFound from "@examples/error_not_found.json";
import errorValidation from "@examples/error_validation_error.json";
import mapExample from "@examples/outbreak_map.json";
import regionHiddenExample from "@examples/outbreak_region_stats_hidden.json";
import regionExample from "@examples/outbreak_region_stats.json";
import { listRegions } from "@/data/regions";
import type { MapRegion, OutbreakMapPeriod, OutbreakMapResponse, RegionStats } from "@/services/queries";

import { outbreakSamples } from "./outbreak-handlers";

const api = (path: string) => `*${path}`;
const DAY_MS = 24 * 60 * 60 * 1000;
const NOW = Date.now();
/** Ngưỡng k ≥ 5 (kiro.md §4 mục 10). Quyết định ngưỡng nằm ở "backend", client không được tự suy ra. */
const MIN_REPORTERS = 5;

const PERIOD_SCALE: Record<OutbreakMapPeriod, number> = { "7d": 0.3, "30d": 1, "90d": 2.2, all: 3.2 };
const PERIOD_DAYS: Record<OutbreakMapPeriod, number> = { "7d": 7, "30d": 30, "90d": 90, all: 180 };

export function isMapPeriod(value: string): value is OutbreakMapPeriod {
  return value in PERIOD_SCALE;
}

function hash(text: string): number {
  let value = 2166136261;
  for (let index = 0; index < text.length; index += 1) {
    value ^= text.charCodeAt(index);
    value = Math.imul(value, 16777619);
  }
  return value >>> 0;
}

interface RegionSample {
  code: string;
  name: string;
  reporters: number | null;
  total: number | null;
  lastReportedOn: string | null;
}

function dateDaysAgo(days: number): string {
  return new Date(NOW - days * DAY_MS).toISOString().slice(0, 10);
}

function exampleCount(code: string): MapRegion | undefined {
  return (mapExample.regions as MapRegion[]).find((item) => item.code === code);
}

/** Số liệu mẫu của MỘT tỉnh trong MỘT chiến dịch và kỳ. `reporters=null` nghĩa là bị ẩn. */
function sampleRegion(campaignId: string, period: OutbreakMapPeriod, code: string, name: string): RegionSample {
  const seed = hash(`${campaignId}:${code}`);
  const fromExample = campaignId === mapExample.campaign_id && period === "30d" ? exampleCount(code) : undefined;
  let reporters: number;
  if (fromExample) {
    reporters = fromExample.count_hidden ? 0 : (fromExample.reporter_count ?? 0);
  } else {
    // Lệch về phía số nhỏ: nhiều tỉnh ít người báo cáo, vài tỉnh nhiều.
    const unit = (seed % 1000) / 1000;
    reporters = Math.floor(unit ** 2.2 * 90 * PERIOD_SCALE[period]);
  }
  if (reporters < MIN_REPORTERS) return { code, name, reporters: null, total: null, lastReportedOn: null };
  const isExampleStats = campaignId === regionExample.campaign_id && period === "30d" && code === regionExample.code;
  return {
    code,
    name,
    reporters,
    total: isExampleStats ? regionExample.report_total : Math.round(reporters * (1.15 + ((seed >>> 10) % 8) / 10)),
    lastReportedOn: isExampleStats
      ? regionExample.last_reported_on
      : dateDaysAgo(1 + ((seed >>> 4) % Math.min(PERIOD_DAYS[period], 28))),
  };
}

export function buildMapSample(campaignId: string, period: OutbreakMapPeriod): OutbreakMapResponse | null {
  const campaign = outbreakSamples.find((item) => item.id === campaignId);
  if (!campaign) return null;
  const regions = listRegions().map((region): MapRegion => {
    const sample = sampleRegion(campaignId, period, region.code, region.name);
    return {
      code: region.code,
      name: region.name,
      reporter_count: sample.reporters,
      count_hidden: sample.reporters === null,
    };
  });
  return {
    campaign_id: campaign.id,
    campaign_title: campaign.title,
    period,
    regions,
    is_sample: true,
    note: mapExample.note,
  };
}

export function buildRegionSample(campaignId: string, period: OutbreakMapPeriod, code: string): RegionStats | null {
  const region = listRegions().find((item) => item.code === code);
  if (!region || !outbreakSamples.some((item) => item.id === campaignId)) return null;
  const sample = sampleRegion(campaignId, period, code, region.name);
  const hidden = sample.reporters === null;
  return {
    code,
    name: region.name,
    campaign_id: campaignId,
    period,
    reporter_count: sample.reporters,
    report_total: sample.total,
    last_reported_on: sample.lastReportedOn,
    count_hidden: hidden,
    is_sample: true,
    note: hidden ? regionHiddenExample.note : regionExample.note,
  };
}

function validationError(field: string) {
  return HttpResponse.json({ error: { ...errorValidation.error, details: { field } } }, { status: 422 });
}

/** Đọc `campaign_id` và `period`. Trả `Response` lỗi 422 nếu thiếu hoặc sai. */
function readParams(url: string): { campaignId: string; period: OutbreakMapPeriod } | Response {
  const params = new URL(url).searchParams;
  const campaignId = params.get("campaign_id");
  if (!campaignId) return validationError("campaign_id");
  const period = params.get("period") ?? "30d";
  if (!isMapPeriod(period)) return validationError("period");
  return { campaignId, period };
}

export const outbreakMapHandlers = [
  http.get(api("/api/outbreaks/map"), ({ request }) => {
    const params = readParams(request.url);
    if (params instanceof Response) return params;
    const body = buildMapSample(params.campaignId, params.period);
    return body ? HttpResponse.json(body) : HttpResponse.json(errorNotFound, { status: 404 });
  }),
  http.get(api("/api/outbreaks/regions/:code"), ({ request, params: path }) => {
    const params = readParams(request.url);
    if (params instanceof Response) return params;
    const body = buildRegionSample(params.campaignId, params.period, String(path.code));
    return body ? HttpResponse.json(body) : HttpResponse.json(errorNotFound, { status: 404 });
  }),
];
