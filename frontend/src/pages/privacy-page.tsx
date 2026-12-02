import { ClearReporterTokenControl } from "@/components/contribute/clear-reporter-token";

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
          "Đóng góp mặc định không được dùng cho thống kê công khai. Chỉ khi bạn bật ô đồng ý riêng, chọn tỉnh/thành và báo cáo khớp một chiến dịch đã biết thì đóng góp mới có thể được tính vào thống kê tổng hợp.",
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
          đều không bắt buộc. Nếu bạn bật ô thống kê, trình duyệt gửi thêm một mã ngẫu nhiên của thiết bị (xem mục
          “Mã ẩn danh trên thiết bị”).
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
            <>
              <Strong>Nếu bạn đồng ý, hệ thống lưu:</Strong> bản tóm tắt đã che toàn bộ thông tin cá nhân, nhóm kịch bản,
              số điện thoại, tài khoản và đường dẫn của kẻ lừa đảo (đã chuẩn hóa), tỉnh/thành và nhóm đối tượng nếu bạn
              chọn, và chiến dịch đã biết mà báo cáo khớp (nếu có). Nếu bạn bật ô thống kê, hệ thống lưu thêm giá trị băm
              của mã ngẫu nhiên trên thiết bị, không lưu chính mã đó.
            </>,
            "Hệ thống không lưu ảnh gốc và không lưu văn bản gốc trong bản ghi đóng góp. Không có GPS, địa chỉ cụ thể, tên trường hay phường, xã.",
            "Đóng góp ở trạng thái “đã tiếp nhận”. Dữ liệu này chưa được xác minh và không được công khai. Đóng góp không bao giờ tự tạo chiến dịch mới và không làm thay đổi số liệu của chiến dịch gốc.",
            "Mỗi báo cáo chỉ đóng góp được một lần.",
            "Bản ghi đóng góp chỉ chứa dữ liệu đã che và có thể được giữ lại sau khi báo cáo gốc hết thời hạn lưu.",
          ]}
        />
        <p>
          <Strong>Khi nào đóng góp được dùng cho thống kê công khai?</Strong> Mặc định là không. Đóng góp chỉ có thể được
          tính khi đủ cả bốn điều kiện: bạn bật ô đồng ý riêng cho thống kê (không bật sẵn), bạn chọn tỉnh/thành, báo cáo
          của bạn khớp một chiến dịch đã biết và đã được duyệt, và tỉnh/thành đó có ít nhất 5 người báo cáo khác nhau.
        </p>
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
          "Thống kê trên bản đồ Ổ dịch cho biết một chiến dịch đang được cộng đồng phát hiện tập trung ở tỉnh/thành nào. Số liệu chính là số người báo cáo khác nhau, kèm tổng số lượt báo cáo hệ thống ghi nhận, và luôn ghi rõ khoảng thời gian.",
          "Một tỉnh/thành chỉ hiển thị số liệu khi có ít nhất 5 người báo cáo khác nhau cho chiến dịch đó. Dưới ngưỡng này mọi số liệu bị ẩn, và việc ẩn do máy chủ quyết định nên số thật không được gửi tới trình duyệt.",
          "Chỉ đóng góp đã bật ô thống kê riêng mới được tính. Đóng góp không có tỉnh/thành, không khớp chiến dịch hoặc gửi trước khi có ô này không bao giờ được tính.",
          "Thống kê không làm thay đổi số liệu gốc của chiến dịch và không tạo chiến dịch mới từ đóng góp.",
          "Số người báo cáo là ước tính theo thiết bị, không phải số người thật. Hai hạn chế đã biết: một người dùng nhiều thiết bị hoặc trình duyệt có thể được tính nhiều lần; và hai khoảng thời gian lồng nhau (ví dụ 7 ngày và 30 ngày) có thể để lộ phần chênh lệch của một nhóm nhỏ.",
        ]}
      />
    ),
  },
  {
    id: "ma-an-danh",
    title: "Mã ẩn danh trên thiết bị",
    body: (
      <>
        <Bullets
          items={[
            "Khi bạn gửi đóng góp có bật ô thống kê, trình duyệt tạo một mã ngẫu nhiên (không liên quan tới tài khoản, email, số điện thoại hay địa chỉ IP) và lưu trên thiết bị này. Hệ thống không tạo mã khi bạn chỉ xem trang, từ chối hoặc đóng góp mà không bật ô thống kê.",
            "Máy chủ chỉ lưu giá trị băm một chiều của mã, dùng để đếm số người báo cáo khác nhau. Không thể từ giá trị băm suy ra bạn là ai.",
            "Xóa dữ liệu trình duyệt hoặc xóa mã bằng nút bên dưới sẽ khiến lần đóng góp sau tạo mã mới, nên được tính như một người báo cáo khác.",
            "Xóa mã chỉ ngắt liên hệ với các đóng góp gửi sau đó. Các đóng góp đã gửi vẫn nằm trong thống kê ẩn danh, vì hệ thống không biết chúng thuộc về mã nào của bạn.",
          ]}
        />
        <ClearReporterTokenControl />
      </>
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
      updated="03/12/2026"
      sections={SECTIONS}
    />
  );
}
