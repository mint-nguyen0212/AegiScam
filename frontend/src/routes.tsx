import type { RouteObject } from "react-router";

import { AppLayout, PublicLayout } from "@/components/layout/layouts";
import { AboutPage } from "@/pages/about-page";
import { ErrorPage, RouteErrorPage } from "@/pages/error-page";
import { LandingPage } from "@/pages/landing-page";
import { LookupPage } from "@/pages/lookup-page";
import { OverviewPage } from "@/pages/overview-page";
import {
  AnalyzePage,
  CampaignPage,
  KnowledgePage,
  KnowledgeTopicPage,
  OutbreakMapPage,
  OutbreaksPage,
  ReportPage,
} from "@/pages/placeholder-pages";
import { PrivacyPage } from "@/pages/privacy-page";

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
      { path: "phan-tich", element: <AnalyzePage /> },
      { path: "phan-tich/:reportId", element: <ReportPage /> },
      { path: "tra-cuu", element: <LookupPage /> },
      { path: "o-dich", element: <OutbreaksPage /> },
      { path: "o-dich/ban-do", element: <OutbreakMapPage /> },
      { path: "o-dich/:campaignId", element: <CampaignPage /> },
      { path: "kien-thuc", element: <KnowledgePage /> },
      { path: "kien-thuc/:slug", element: <KnowledgeTopicPage /> },
    ],
  },
];
