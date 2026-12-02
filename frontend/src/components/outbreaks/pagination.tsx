import { ChevronLeft, ChevronRight } from "lucide-react";

import { Button } from "@/components/ui/button";

interface PaginationProps {
  page: number;
  totalPages: number;
  onChange: (page: number) => void;
}

/** Phân trang "Trước"/"Sau" kèm "Trang x/y". Không hiển thị khi chỉ có một trang. */
export function Pagination({ page, totalPages, onChange }: PaginationProps) {
  if (totalPages <= 1) return null;
  return (
    <nav aria-label="Phân trang danh sách Ổ dịch" className="flex items-center justify-between gap-3">
      <Button variant="secondary" disabled={page <= 1} onClick={() => onChange(page - 1)}>
        <ChevronLeft aria-hidden className="size-4" />
        Trước
      </Button>
      <p aria-current="page" className="text-body-sm font-semibold">
        Trang {page}/{totalPages}
      </p>
      <Button variant="secondary" disabled={page >= totalPages} onClick={() => onChange(page + 1)}>
        Sau
        <ChevronRight aria-hidden className="size-4" />
      </Button>
    </nav>
  );
}
