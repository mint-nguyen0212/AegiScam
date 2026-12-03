import { createContext, useContext } from "react";

/** Bản nháp bằng chứng của lần gửi gần nhất. Chỉ nằm trong bộ nhớ, không lưu vào storage. */
export interface AnalysisDraft {
  text: string;
  images: File[];
}

export interface AnalysisDraftContextValue {
  draft: AnalysisDraft | null;
  saveDraft: (draft: AnalysisDraft) => void;
}

export const AnalysisDraftContext = createContext<AnalysisDraftContextValue | null>(null);

export function useAnalysisDraft(): AnalysisDraftContextValue {
  const value = useContext(AnalysisDraftContext);
  if (!value) throw new Error("useAnalysisDraft phải dùng bên trong AnalysisDraftLayout");
  return value;
}

/** State của `<Link>` để trang nhập khôi phục bản nháp (nút "Chỉnh bằng chứng", "Thử lại"). */
export interface RestoreDraftState {
  restoreDraft: true;
}

export function isRestoreDraftState(value: unknown): value is RestoreDraftState {
  return typeof value === "object" && value !== null && (value as RestoreDraftState).restoreDraft === true;
}
