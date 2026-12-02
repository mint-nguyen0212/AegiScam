import { Bullets, ContentPage, Strong, type ContentSection } from "./content-page";

/**
 * Nội dung dựa trên hành vi hiện có của hệ thống (kiro.md §4, §12, §13, D2, D6, D7, D8, DATA_SCHEMA).
 * Khi đổi hành vi lưu trữ hoặc provider, phải sửa trang này. Bản cuối cần người phụ trách duyệt.
 */
const SECTIONS: ContentSection[] = [
  {
    id: "tom-tat",
    title: "Tóm tắt",
    body: (
      <Bullets
        items={[
          "Bạn dùng được mọi chức năng mà không cần đăng nhập. Hệ thống không hỏi tên, email hay số điện thoại của bạn.",
          "Thông tin cá nhân trong nội dung bạn gửi được che trước khi lưu.",
          "Ảnh gốc nằm trong kho lưu trữ riêng tư. Báo cáo có thời hạn lưu 30 ngày.",
          "Đóng góp dữ liệu cho cộng đồng là tùy chọn. Từ chối không ảnh hưởng tới kết quả phân tích của bạn.",
          "Hệ thống không thu vị trí GPS và không tự lấy vị trí thiết bị.",
        ]}
      />
    ),
  },
  {
    id: "du-lieu-thu-thap",
    title: "Dữ liệu bạn gửi",
    body: (
      <>
        <p>
          <Strong>Khi phân tích:</Strong> văn bản (tối đa 5.000 ký tự) và tối đa 6 ảnh định dạng JPEG, PNG hoặc WebP,
          mỗi ảnh không quá 5 MB. Bạn cần gửi ít nhất văn bản hoặc một ảnh.
        </p>
        <p>
          <Strong>Khi tra cứu:</Strong> loại giá trị (số điện thoại, số tài khoản hoặc đường dẫn) và giá trị cần tra. Giá
          trị tra cứu không được ghi vào nhật ký hệ thống.
        </p>
        <p>
          <Strong>Khi hỏi Trợ lý AI:</Strong> câu hỏi của bạn về một báo cáo hoặc một chiến dịch.
        </p>
        <p>
          <Strong>Khi đóng góp (nếu bạn đồng ý):</Strong> tỉnh hoặc thành phố và nhóm đối tượng, nếu bạn tự chọn. Cả hai
          đều không bắt buộc.
        </p>
      </>
    ),
  },
  {
    id: "xu-ly",
    title: "Cách hệ thống xử lý",
    body: (
      <>
        <Bullets
          items={[
            <>
              <Strong>Che thông tin cá nhân.</Strong> Số điện thoại, số tài khoản, số thẻ, CCCD hoặc CMND, email và mã OTP
              của bạn hoặc người khác được thay bằng nhãn như [PHONE] trước khi lưu. Chỉ số điện thoại, tài khoản, đường
              dẫn mà kẻ lừa đảo dùng mới được giữ lại để tra Blocklist.
            </>,
            <>
              <Strong>Mô hình AI.</Strong> Nội dung được gửi tới mô hình qua OpenRouter, với chế độ không lưu dữ liệu và
              không cho phép dùng để huấn luyện. Nếu không có nhà cung cấp nào đáp ứng chính sách này, yêu cầu bị từ chối
              thay vì gửi đi nơi khác.
            </>,
            <>
              <Strong>Đối chiếu chiến dịch.</Strong> Chỉ phần mô tả đã che thông tin cá nhân (tóm tắt, thủ thuật, hành
              động bị yêu cầu) được gửi tới dịch vụ tạo vector (Voyage AI). Ảnh không được gửi tới dịch vụ này.
            </>,
            <>
              <Strong>Tra cứu Blocklist.</Strong> Chỉ so khớp trong cơ sở dữ liệu. Không gọi AI và không mở đường dẫn bạn
              nhập.
            </>,
            <>
              <Strong>Nhật ký hệ thống.</Strong> Chỉ ghi mã báo cáo, mã trạng thái và thời lượng xử lý. Không ghi nội dung
              bạn gửi.
            </>,
          ]}
        />
      </>
    ),
  },
  {
    id: "luu-tru",
    title: "Lưu trữ và thời hạn",
    body: (
      <Bullets
        items={[
          "Ảnh gốc được lưu trong kho riêng tư. Ảnh chỉ xem được qua đường dẫn có hiệu lực 5 phút.",
          "Kết quả phân tích được lưu ở dạng đã che thông tin cá nhân. Văn bản gốc bạn gửi không được lưu vào cơ sở dữ liệu.",
          "Mỗi báo cáo có thời hạn lưu 30 ngày. Sau thời hạn này, báo cáo và ảnh được xóa.",
          "Mã báo cáo là một chuỗi ngẫu nhiên khó đoán. Không có trang nào liệt kê báo cáo của người khác. Hãy chỉ chia sẻ đường dẫn kết quả với người bạn tin tưởng.",
          "Lịch sử trò chuyện với Trợ lý AI được lưu theo phiên, ở dạng đã che thông tin cá nhân.",
        ]}
      />
    ),
  },
  {
    id: "dong-gop",
    title: "Đóng góp dữ liệu cho cộng đồng",
    body: (
      <>
        <p>
          Sau khi có kết quả, bạn có thể chọn đóng góp để giúp nhận diện các kịch bản lừa đảo đang lan rộng. Đây là lựa
          chọn tự nguyện.
        </p>
        <Bullets
          items={[
            "Nếu bạn từ chối, hệ thống không ghi gì thêm. Kết quả phân tích của bạn giữ nguyên.",
            "Nếu bạn đồng ý, hệ thống chỉ lưu: tóm tắt đã che toàn bộ thông tin cá nhân, nhóm kịch bản, số điện thoại, tài khoản, đường dẫn của kẻ lừa đảo đã chuẩn hóa, và tỉnh, thành phố, nhóm đối tượng nếu bạn chọn.",
            "Đóng góp ở trạng thái “đã tiếp nhận”. Dữ liệu này chưa được xác minh, không được công khai, chưa dùng cho thống kê công khai và không tự tạo chiến dịch mới.",
            "Mỗi báo cáo chỉ đóng góp được một lần.",
            "Bản ghi đóng góp chỉ chứa dữ liệu đã che và có thể được giữ lại sau khi báo cáo gốc hết thời hạn lưu.",
          ]}
        />
      </>
    ),
  },
  {
    id: "thong-ke",
    title: "Thống kê và vị trí",
    body: (
      <Bullets
        items={[
          "Thống kê khu vực chỉ ở cấp tỉnh hoặc thành phố. Hệ thống không thu GPS, địa chỉ cụ thể hay phường, xã.",
          "Một khu vực chỉ hiển thị số liệu khi có ít nhất 5 người báo cáo khác nhau. Dưới ngưỡng này số liệu bị ẩn.",
          "Số liệu luôn ghi rõ khoảng thời gian và được diễn đạt là số lượt báo cáo hệ thống ghi nhận.",
        ]}
      />
    ),
  },
  {
    id: "du-lieu-mau",
    title: "Dữ liệu mẫu",
    body: (
      <p>
        Chiến dịch, Blocklist và thống kê trên AegiScam hiện là dữ liệu mẫu phục vụ trình diễn. Mọi dữ liệu mẫu đều có
        nhãn “Dữ liệu mẫu”. Số điện thoại, tài khoản và tên miền trong dữ liệu mẫu là giá trị tự đặt, không phải thông tin
        của người thật.
      </p>
    ),
  },
];

export function PrivacyPage() {
  return (
    <ContentPage
      eyebrow="Quyền riêng tư"
      title="Quyền riêng tư và dữ liệu"
      lead={
        <p>
          Trang này giải thích AegiScam thu những dữ liệu nào, dùng vào việc gì, lưu bao lâu và bạn có những lựa chọn
          nào khi đóng góp dữ liệu.
        </p>
      }
      updated="02/12/2026"
      sections={SECTIONS}
    />
  );
}
