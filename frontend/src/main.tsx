import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { createBrowserRouter, RouterProvider } from "react-router";

import "./index.css";
import { ApiError } from "./services/api";
import { routes } from "./routes";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      // Lỗi 4xx là lỗi của yêu cầu, gọi lại không giúp được gì.
      retry: (count, error) => !(error instanceof ApiError && error.status >= 400 && error.status < 500) && count < 2,
    },
  },
});

/**
 * MSW chỉ chạy khi đồng thời là dev server và `VITE_ENABLE_MSW=true` (T-07 mục 6). Điều kiện
 * `import.meta.env.DEV` là hằng số lúc build, nên Vite bỏ toàn bộ nhánh này khỏi bản production.
 */
async function enableMocking(): Promise<void> {
  if (import.meta.env.DEV && import.meta.env.VITE_ENABLE_MSW === "true") {
    const { startMockWorker } = await import("./mocks/browser");
    await startMockWorker();
  }
}

const router = createBrowserRouter(routes);

void enableMocking().then(() => {
  const root = document.getElementById("root");
  if (!root) throw new Error("Thiếu phần tử #root");
  createRoot(root).render(
    <StrictMode>
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>
    </StrictMode>,
  );
});
