import { lazy, Suspense } from "react";

import { LoadingState } from "@/components/feedback/states";

// Trang bản đồ kéo theo d3-geo và file hình học 34 tỉnh/thành, nên chỉ tải khi người dùng mở bản đồ.
const OutbreakMapPage = lazy(() =>
  import("./outbreak-map-page").then((module) => ({ default: module.OutbreakMapPage })),
);

export function LazyOutbreakMapPage() {
  return (
    <Suspense fallback={<LoadingState title="Đang tải bản đồ…" />}>
      <OutbreakMapPage />
    </Suspense>
  );
}
