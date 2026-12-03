import { setupWorker } from "msw/browser";

import { handlers } from "./handlers";

/** Chỉ được import động từ `main.tsx` trong dev. Không import tĩnh ở bất kỳ đâu. */
export async function startMockWorker(): Promise<void> {
  const worker = setupWorker(...handlers);
  await worker.start({ onUnhandledRequest: "bypass", quiet: true });
  console.info("[MSW] Đang dùng dữ liệu mô phỏng từ docs/contracts/examples");
}
