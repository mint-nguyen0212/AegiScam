import { useMemo, useState } from "react";
import { Outlet } from "react-router";

import { AnalysisDraftContext, type AnalysisDraft } from "./draft-context";

/**
 * Route cha của `/phan-tich` và `/phan-tich/:reportId`. Giữ bản nháp trong state của React để
 * trang kết quả có thể đưa người dùng về trang nhập với đúng nội dung đã gửi. Rời khỏi hai route
 * này hoặc tải lại trang thì bản nháp mất, đúng với cam kết không lưu bền vững.
 */
export function AnalysisDraftLayout() {
  const [draft, setDraft] = useState<AnalysisDraft | null>(null);
  const value = useMemo(() => ({ draft, saveDraft: setDraft }), [draft]);
  return (
    <AnalysisDraftContext.Provider value={value}>
      <Outlet />
    </AnalysisDraftContext.Provider>
  );
}
