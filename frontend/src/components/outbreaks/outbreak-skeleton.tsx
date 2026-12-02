/** Khung chờ cho danh sách Ổ dịch. Vùng này là `role="status"` để trình đọc màn hình biết đang tải. */
export function OutbreakListSkeleton({ count = 6 }: { count?: number }) {
  return (
    <div role="status" aria-busy="true" data-testid="outbreak-skeleton">
      <span className="sr-only">Đang tải danh sách Ổ dịch…</span>
      <ul aria-hidden className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {Array.from({ length: count }, (_, index) => (
          <li
            key={index}
            className="h-52 animate-pulse rounded-card border border-line bg-white/[0.04]"
          />
        ))}
      </ul>
    </div>
  );
}
