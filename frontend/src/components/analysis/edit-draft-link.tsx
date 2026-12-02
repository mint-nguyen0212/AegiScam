import { ButtonLink, type ButtonLinkProps } from "@/components/ui/button";

import type { RestoreDraftState } from "./draft-context";

const RESTORE: RestoreDraftState = { restoreDraft: true };

/** Về trang nhập và khôi phục bản nháp (văn bản, ảnh đã chọn) của lần gửi gần nhất, nếu còn trong bộ nhớ. */
export function EditDraftLink(props: Omit<ButtonLinkProps, "to" | "state">) {
  return <ButtonLink to="/phan-tich" state={RESTORE} {...props} />;
}
