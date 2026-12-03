import { useState } from "react";

import { Button } from "@/components/ui/button";
import { clearReporterToken } from "@/lib/reporter-token";

export const CLEAR_TOKEN_BUTTON_TEXT = "Xóa mã ẩn danh trên thiết bị này";
export const CLEAR_TOKEN_DONE_TEXT =
  "Đã xóa mã ẩn danh khỏi thiết bị này. Các đóng góp bạn gửi sau đó sẽ dùng mã mới. Các đóng góp đã gửi trước đó vẫn nằm trong thống kê ẩn danh vì hệ thống không biết chúng thuộc về mã nào của bạn.";

/** Nút xóa mã ẩn danh của thiết bị (D12). Xóa xong hiển thị xác nhận bằng văn bản, đọc được bằng trình đọc màn hình. */
export function ClearReporterTokenControl() {
  const [cleared, setCleared] = useState(false);

  function handleClick() {
    clearReporterToken();
    setCleared(true);
  }

  return (
    <div className="space-y-3">
      <Button variant="secondary" onClick={handleClick} className="h-11">
        {CLEAR_TOKEN_BUTTON_TEXT}
      </Button>
      {/* Vùng thông báo luôn có trong DOM để trình đọc màn hình đọc được nội dung khi nó xuất hiện. */}
      <p role="status" className="text-body-sm text-fg">
        {cleared ? CLEAR_TOKEN_DONE_TEXT : null}
      </p>
    </div>
  );
}
