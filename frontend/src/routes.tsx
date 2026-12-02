import type { RouteObject } from "react-router";

import { AnalysisDraftLayout } from "@/components/analysis/draft-layout";
import { AppLayout, PublicLayout } from "@/components/layout/layouts";
import { AboutPage } from "@/pages/about-page";
import { AnalyzePage } from "@/pages/analyze-page";
import { CampaignPage } from "@/pages/campaign-page";
import { ErrorPage, RouteErrorPage } from "@/pages/error-page";
import { LandingPage } from "@/pages/landing-page";
import { LookupPage } from "@/pages/lookup-page";
import { OutbreaksPage } from "@/pages/outbreaks-page";
import { OverviewPage } from "@/pages/overview-page";
import { KnowledgePage } from "@/pages/knowledge-page";
import { LazyKnowledgeTopicPage } from "@/pages/knowledge-topic-lazy";
import { LazyOutbreakMapPage } from "@/pages/outbreak-map-lazy";
import { PrivacyPage } from "@/pages/privacy-page";
import { ReportPage } from "@/pages/report-page";

/**
 * Bản đồ route (docs/DESIGN.md §5). Public dùng PublicLayout, ứng dụng dùng AppLayout.
 * Kiến thức là mục cấp một trong header, nên dùng `/kien-thuc` thay cho `/o-dich/kien-thuc` của T-07 gốc.
 */
export const routes: RouteObject[] = [
  {
    element: <PublicLayout />,
    errorElement: <RouteErrorPage />,
    children: [
      { index: true, element: <LandingPage /> },
      { path: "gioi-thieu", element: <AboutPage /> },
      { path: "quyen-rieng-tu", element: <PrivacyPage /> },
      { path: "*", element: <ErrorPage /> },
    ],
  },
  {
    element: <AppLayout />,
    errorElement: <RouteErrorPage />,
    children: [
      { path: "tong-quan", element: <OverviewPage /> },
      {
        // Giữ bản nháp trong bộ nhớ giữa trang nhập và trang kết quả (T-08).
        path: "phan-tich",
        element: <AnalysisDraftLayout />,
        children: [
          { index: true, element: <AnalyzePage /> },
          { path: ":reportId", element: <ReportPage /> },
        ],
      },
      { path: "tra-cuu", element: <LookupPage /> },
      { path: "o-dich", element: <OutbreaksPage /> },
      { path: "o-dich/ban-do", element: <LazyOutbreakMapPage /> },
      { path: "o-dich/:campaignId", element: <CampaignPage /> },
      { path: "kien-thuc", element: <KnowledgePage /> },
      { path: "kien-thuc/:slug", element: <LazyKnowledgeTopicPage /> },
    ],
  },
];
