import { Link } from "react-router";

import { ButtonLink } from "@/components/ui/button";

import { Bullets, ContentPage, Strong, type ContentSection } from "./content-page";

const link = "font-semibold text-brand-pink underline-offset-4 hover:underline";

const SECTIONS: ContentSection[] = [
  {
    id: "muc-tieu",
    title: "Mục tiêu",
    body: (
      <>
        <p>
          Lừa đảo qua tin nhắn, cuộc gọi và mạng xã hội thay đổi kịch bản liên tục. Người nhận thường phải tự quyết
          định trong vài phút, dưới áp lực thời gian. AegiScam giúp bạn có thêm một góc nhìn dựa trên bằng chứng trước
          khi làm theo yêu cầu chuyển tiền, cung cấp mã OTP hay bấm vào đường dẫn lạ.
        </p>
        <p>
          AegiScam là dự án dự thi <Strong>MoMo Tech Contest 2026</Strong>.
        </p>
      </>
    ),
  },
  {
    id: "chuc-nang",
    title: "Ba khu vực chức năng",
    body: (
      <Bullets
        items={[
          <>
            <Strong>Phân tích.</Strong> Bạn gửi văn bản và tối đa 6 ảnh của cùng một sự việc. Hệ thống trả về một trong
            bốn kết quả: khớp chiến dịch đã biết, biến thể của chiến dịch đã biết, kịch bản mới tiềm năng, hoặc chưa đủ
            bằng chứng. Khi không thấy dấu hiệu lừa đảo rõ ràng, kết quả là chưa đủ bằng chứng và nêu rõ điều đó.
          </>,
          <>
            <Strong>Tra cứu.</Strong> Kiểm tra một số điện thoại, số tài khoản hoặc đường dẫn trong Blocklist. Kết quả là
            đã ghi nhận, đang xác minh, hoặc chưa ghi nhận. Tra cứu không gọi AI và không mở đường dẫn bạn nhập.
          </>,
          <>
            <Strong>Ổ dịch.</Strong> Danh sách các chiến dịch lừa đảo đã được duyệt, kèm diễn biến, thủ thuật, dấu hiệu
            nhận biết và thư viện kiến thức theo từng kịch bản.
          </>,
        ]}
      />
    ),
  },
  {
    id: "cach-hoat-dong",
    title: "Cách hoạt động",
    body: (
      <ol className="space-y-4">
        {[
          ["Tiếp nhận", "Mỗi lần gửi tạo một báo cáo. Nhiều ảnh là nhiều bằng chứng của cùng một báo cáo."],
          [
            "Đọc và trích xuất",
            "Mô hình AI đọc chữ trong ảnh, tóm tắt nội dung, nhận diện hành động bị yêu cầu, thủ thuật tâm lý và các số điện thoại, tài khoản, đường dẫn mà người gửi dùng.",
          ],
          [
            "Đối chiếu",
            "Các thực thể đáng ngờ được tra trong Blocklist. Nội dung đã che thông tin cá nhân được so với mô tả các chiến dịch đã duyệt.",
          ],
          [
            "Quyết định",
            "Quy tắc kết hợp độ tương đồng, thực thể trùng và số dấu hiệu để chọn kết quả. Kết quả luôn kèm lý do, giới hạn và khuyến nghị.",
          ],
        ].map(([title, body], index) => (
          <li key={title} className="flex gap-4">
            <span className="grid size-8 shrink-0 place-items-center rounded-full border border-line-strong text-caption font-bold text-brand-pink">
              {index + 1}
            </span>
            <span>
              <Strong>{title}.</Strong> {body}
            </span>
          </li>
        ))}
      </ol>
    ),
  },
  {
    id: "gioi-han",
    title: "Giới hạn của sản phẩm",
    body: (
      <>
        <Bullets
          items={[
            "AI hỗ trợ nhận diện, không thay thế xác minh của bạn. Hãy kiểm tra qua kênh chính thức của ngân hàng, cơ quan hoặc người thân trước khi làm theo.",
            "Chưa có trong Blocklist không có nghĩa là an toàn. Kẻ lừa đảo thường đổi số và tài khoản mới.",
            "Kịch bản mới tiềm năng chỉ là ứng viên cần người xem xét. Nó không được công khai và chưa phải chiến dịch đã xác nhận.",
            "Chỉ chiến dịch đã được duyệt mới hiển thị công khai. Thống kê theo khu vực chỉ hiện khi có ít nhất 5 người báo cáo khác nhau.",
            "Dữ liệu chiến dịch, Blocklist và thống kê hiện là dữ liệu mẫu phục vụ trình diễn, luôn có nhãn “Dữ liệu mẫu”.",
            "Ảnh mờ, nội dung quá ngắn hoặc thiếu ngữ cảnh làm giảm độ tin cậy. Kết quả khi đó sẽ ghi rõ giới hạn.",
          ]}
        />
      </>
    ),
  },
  {
    id: "du-lieu",
    title: "Dữ liệu và quyền riêng tư",
    body: (
      <p>
        Bạn không cần đăng nhập. Thông tin cá nhân của bạn được che trước khi lưu, và việc đóng góp dữ liệu là tùy
        chọn. Chi tiết ở trang{" "}
        <Link to="/quyen-rieng-tu" className={link}>
          Quyền riêng tư và dữ liệu
        </Link>
        .
      </p>
    ),
  },
];

export function AboutPage() {
  return (
    <>
      <ContentPage
        eyebrow="Giới thiệu"
        title="AegiScam nhận diện lừa đảo dựa trên bằng chứng"
        lead={
          <p>
            Một công cụ giúp bạn đọc kỹ tin nhắn đáng ngờ, tra cứu số điện thoại, tài khoản, đường dẫn, và hiểu các chiến
            dịch lừa đảo đang lan rộng.
          </p>
        }
        sections={SECTIONS}
      />
      <div className="border-t border-line">
        <div className="mx-auto flex w-full max-w-[1200px] flex-col items-start gap-4 px-5 py-14 sm:flex-row sm:items-center sm:justify-between sm:px-8">
          <p className="text-card font-semibold">Bạn vừa nhận một tin nhắn đáng ngờ?</p>
          <ButtonLink to="/phan-tich" size="lg">
            Kiểm tra ngay
          </ButtonLink>
        </div>
      </div>
    </>
  );
}
