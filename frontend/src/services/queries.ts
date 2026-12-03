/**
 * Hook TanStack Query cho từng endpoint có trong `docs/contracts/openapi.json`.
 * Màn hình (T-08, T-09, T-11, T-12, T-13) dùng các hook này, không gọi `fetch` trực tiếp.
 */
import { useMutation, useQuery } from "@tanstack/react-query";

import { apiRequest, buildAnalyzeForm, type ApiError, type Schemas } from "./api";
import type { operations } from "@/types/api";

export type HealthStatus = { status: "ok" | "error"; ai_mode: "stub" | "real"; db: "ok" | "down" };
export type ReportResponse = Schemas["ReportResponse"];
export type AnalyzeAccepted = Schemas["AnalyzeAccepted"];
export type BlocklistLookupResponse = Schemas["BlocklistLookupResponse"];
export type BlocklistLookupQuery = operations["blocklist_lookup_api_blocklist_lookup_get"]["parameters"]["query"];
export type OutbreakListQuery = NonNullable<
  operations["list_outbreaks_api_outbreaks_get"]["parameters"]["query"]
>;
export type OutbreakPage = Schemas["Page_OutbreakListItem_"];
export type CampaignDetail = Schemas["CampaignDetail"];
export type OutbreakMapResponse = Schemas["MapResponse"];
export type MapRegion = Schemas["MapRegion"];
export type RegionStats = Schemas["RegionStats"];
export type OutbreakMapPeriod = OutbreakMapResponse["period"];
export type KnowledgeTopicSummary = Schemas["KnowledgeTopicSummary"];
export type KnowledgeTopic = Schemas["KnowledgeTopic"];
export type ChatRequest = Schemas["ChatRequest"];
export type ChatResponse = Schemas["ChatResponse"];
export type ContributeRequest = Schemas["ContributeRequest"];
export type ContributeResponse = Schemas["ContributeResponse"];

/** D5: frontend poll lần đầu sau 1,5 giây, tăng dần đến 4 giây. Bỏ cuộc sau 120 giây (ở màn hình). */
export function reportPollInterval(attempt: number): number {
  return Math.min(1500 + attempt * 500, 4000);
}

export const queryKeys = {
  health: ["health"] as const,
  report: (reportId: string) => ["report", reportId] as const,
  blocklist: (query: BlocklistLookupQuery) => ["blocklist", query.type, query.value] as const,
  outbreaks: (query: OutbreakListQuery) => ["outbreaks", query] as const,
  campaign: (campaignId: string) => ["campaign", campaignId] as const,
  outbreakMap: (campaignId: string, period: OutbreakMapPeriod) => ["outbreak-map", campaignId, period] as const,
  regionStats: (code: string, campaignId: string, period: OutbreakMapPeriod) =>
    ["region-stats", code, campaignId, period] as const,
  knowledgeTopics: ["knowledge", "topics"] as const,
  knowledgeTopic: (slug: string) => ["knowledge", "topic", slug] as const,
};

export function useHealth() {
  return useQuery<HealthStatus, ApiError>({
    queryKey: queryKeys.health,
    queryFn: ({ signal }) => apiRequest<HealthStatus>("/health", { signal }),
    staleTime: 60_000,
    retry: 1,
  });
}

export function useAnalyze() {
  return useMutation<AnalyzeAccepted, ApiError, { text?: string | null; images?: readonly File[] }>({
    mutationFn: (input) =>
      apiRequest<AnalyzeAccepted>("/api/reports/analyze", { method: "POST", body: buildAnalyzeForm(input) }),
  });
}

/** `poll=false` dừng việc poll (màn hình đã bỏ cuộc sau 120 giây, D5). Mặc định poll khi còn `processing`. */
export function useReport(reportId: string | undefined, options: { poll?: boolean } = {}) {
  const { poll = true } = options;
  return useQuery<ReportResponse, ApiError>({
    queryKey: queryKeys.report(reportId ?? ""),
    queryFn: ({ signal }) =>
      apiRequest<ReportResponse>(`/api/reports/${encodeURIComponent(reportId ?? "")}`, { signal }),
    enabled: Boolean(reportId),
    // `dataUpdateCount` đã là 1 sau lần tải đầu, nên trừ 1 để lần poll đầu tiên đúng 1,5 giây.
    refetchInterval: (query) =>
      poll && query.state.data?.status === "processing"
        ? reportPollInterval(Math.max(0, query.state.dataUpdateCount - 1))
        : false,
    retry: false,
  });
}

export function useBlocklistLookup(query: BlocklistLookupQuery | null) {
  return useQuery<BlocklistLookupResponse, ApiError>({
    queryKey: query ? queryKeys.blocklist(query) : ["blocklist", "idle"],
    queryFn: ({ signal }) =>
      apiRequest<BlocklistLookupResponse>("/api/blocklist/lookup", { query: query ?? undefined, signal }),
    enabled: Boolean(query?.value),
    retry: false,
  });
}

export function useOutbreaks(query: OutbreakListQuery = {}) {
  return useQuery<OutbreakPage, ApiError>({
    queryKey: queryKeys.outbreaks(query),
    queryFn: ({ signal }) => apiRequest<OutbreakPage>("/api/outbreaks", { query, signal }),
  });
}

export function useCampaign(campaignId: string | undefined) {
  return useQuery<CampaignDetail, ApiError>({
    queryKey: queryKeys.campaign(campaignId ?? ""),
    queryFn: ({ signal }) =>
      apiRequest<CampaignDetail>(`/api/outbreaks/campaigns/${encodeURIComponent(campaignId ?? "")}`, {
        signal,
      }),
    enabled: Boolean(campaignId),
  });
}

export interface OutbreakMapParams {
  campaignId: string | undefined;
  period: OutbreakMapPeriod;
}

/**
 * Bản đồ của MỘT chiến dịch (D12). Đổi kỳ thì giữ dữ liệu kỳ trước trong lúc tải để bản đồ không nháy;
 * đổi chiến dịch thì KHÔNG giữ, vì số của chiến dịch cũ không được hiện dưới tên chiến dịch mới.
 */
export function useOutbreakMap({ campaignId, period }: OutbreakMapParams) {
  return useQuery<OutbreakMapResponse, ApiError>({
    queryKey: queryKeys.outbreakMap(campaignId ?? "", period),
    queryFn: ({ signal }) =>
      apiRequest<OutbreakMapResponse>("/api/outbreaks/map", {
        query: { campaign_id: campaignId, period },
        signal,
      }),
    enabled: Boolean(campaignId),
    placeholderData: (previousData, previousQuery) =>
      previousQuery?.queryKey[1] === campaignId ? previousData : undefined,
  });
}

export interface RegionStatsParams extends OutbreakMapParams {
  code: string | null | undefined;
}

/** Chi tiết một tỉnh/thành. Chỉ gọi khi người dùng chọn tỉnh (`code` khác rỗng). */
export function useRegionStats({ code, campaignId, period }: RegionStatsParams) {
  return useQuery<RegionStats, ApiError>({
    queryKey: queryKeys.regionStats(code ?? "", campaignId ?? "", period),
    queryFn: ({ signal }) =>
      apiRequest<RegionStats>(`/api/outbreaks/regions/${encodeURIComponent(code ?? "")}`, {
        query: { campaign_id: campaignId, period },
        signal,
      }),
    enabled: Boolean(code) && Boolean(campaignId),
  });
}

export function useKnowledgeTopics() {
  return useQuery<KnowledgeTopicSummary[], ApiError>({
    queryKey: queryKeys.knowledgeTopics,
    queryFn: ({ signal }) => apiRequest<KnowledgeTopicSummary[]>("/api/knowledge/topics", { signal }),
  });
}

export function useKnowledgeTopic(slug: string | undefined) {
  return useQuery<KnowledgeTopic, ApiError>({
    queryKey: queryKeys.knowledgeTopic(slug ?? ""),
    queryFn: ({ signal }) =>
      apiRequest<KnowledgeTopic>(`/api/knowledge/topics/${encodeURIComponent(slug ?? "")}`, { signal }),
    enabled: Boolean(slug),
  });
}

export function useAssistantChat() {
  return useMutation<ChatResponse, ApiError, ChatRequest>({
    mutationFn: (body) => apiRequest<ChatResponse>("/api/assistant/chat", { method: "POST", json: body }),
  });
}

export function useContribute(reportId: string) {
  return useMutation<ContributeResponse, ApiError, ContributeRequest>({
    mutationFn: (body) =>
      apiRequest<ContributeResponse>(`/api/reports/${encodeURIComponent(reportId)}/contribute`, {
        method: "POST",
        json: body,
      }),
  });
}
