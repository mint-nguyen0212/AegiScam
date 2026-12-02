import { useEffect, useState } from "react";

import { useReport } from "@/services/queries";

/** D5: bỏ cuộc sau 120 giây kể từ lúc mở trang kết quả. Backend tự đánh dấu `failed` sau 90 giây. */
export const POLL_GIVE_UP_MS = 120_000;

/**
 * Theo dõi một report cho tới khi `completed` hoặc `failed`.
 * Khoảng poll do `useReport` quyết định (1,5 giây tăng dần tới 4 giây, dừng khi hết `processing`).
 * Hook này thêm đồng hồ bỏ cuộc: hết 120 giây mà vẫn `processing` thì dừng poll và báo `timedOut`.
 */
export function useReportPolling(reportId: string | undefined) {
  const [giveUpFor, setGiveUpFor] = useState<string | null>(null);
  const timedOut = reportId !== undefined && giveUpFor === reportId;
  const query = useReport(reportId, { poll: !timedOut });

  const status = query.data?.status;
  const settled = status === "completed" || status === "failed" || (query.isError && !query.data);

  useEffect(() => {
    if (!reportId || settled || timedOut) return;
    const timer = setTimeout(() => setGiveUpFor(reportId), POLL_GIVE_UP_MS);
    return () => clearTimeout(timer);
  }, [reportId, settled, timedOut]);

  return {
    query,
    /** Đã hết 120 giây mà báo cáo vẫn chưa xong. Màn hình nên mời người dùng kiểm tra lại hoặc gửi lại. */
    timedOut,
    /** Đang chờ kết quả thật sự: đã biết là `processing` và chưa bỏ cuộc. Dùng để bật cảnh báo rời trang. */
    isWaiting: status === "processing" && !timedOut,
    /** Bắt đầu lại đồng hồ 120 giây và tải lại ngay. */
    resume: () => {
      setGiveUpFor(null);
      void query.refetch();
    },
  };
}
