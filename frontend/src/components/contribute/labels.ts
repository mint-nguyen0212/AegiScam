/** Nhãn tiếng Việt cho các lựa chọn của khối Đóng góp ẩn danh (D10). Giá trị enum giữ nguyên tiếng Anh. */
import type { Schemas } from "@/services/api";

export type AudienceGroup = Schemas["AudienceGroup"];

export const AUDIENCE_GROUP_LABEL: Record<AudienceGroup, string> = {
  student: "Học sinh, sinh viên",
  office_worker: "Nhân viên văn phòng",
  elderly: "Người lớn tuổi",
  jobseeker: "Người tìm việc",
  small_business: "Người kinh doanh nhỏ",
  other: "Khác",
};

/** Thứ tự hiển thị trong ô chọn. */
export const AUDIENCE_GROUPS: readonly AudienceGroup[] = [
  "student",
  "office_worker",
  "elderly",
  "jobseeker",
  "small_business",
  "other",
];

export const RECEIVED_TEXT = "Đã tiếp nhận đóng góp. Dữ liệu chưa được xác minh và chưa dùng cho thống kê công khai.";
export const DECLINED_TEXT = "Đã ghi nhận lựa chọn của bạn. Kết quả phân tích không bị ảnh hưởng.";
export const ALREADY_CONTRIBUTED_TEXT = "Báo cáo này đã được đóng góp trước đó.";
export const NOT_READY_TEXT = "Kết quả chưa sẵn sàng, thử lại sau.";
export const REPORT_GONE_TEXT = "Báo cáo này không còn nên chưa ghi nhận được đóng góp.";

export const CONTRIBUTE_HEADING = "Đóng góp ẩn danh";
