import { ArrowRight, BookOpen, Lock, Radar, ScanSearch, Search, ShieldCheck } from "lucide-react";
import type { ReactNode } from "react";

import { ButtonLink } from "@/components/ui/button";
import { Card, Container, SectionHeading } from "@/components/ui/layout";

const FEATURES: Array<{ icon: ReactNode; title: string; body: string; to: string; cta: string }> = [
  {
    icon: <ScanSearch aria-hidden className="size-5" />,
    title: "Phân tích bằng chứng",
    body: "Dán tin nhắn hoặc tải tối đa 6 ảnh chụp màn hình của cùng một sự việc. AI đọc nội dung, nhận diện kịch bản và đối chiếu với các chiến dịch đã biết.",
    to: "/phan-tich",
    cta: "Phân tích ngay",
  },
  {
    icon: <Search aria-hidden className="size-5" />,
    title: "Tra cứu Blocklist",
    body: "Kiểm tra một số điện thoại, số tài khoản hoặc đường dẫn đã có trong danh sách báo cáo hay chưa. Tra cứu không dùng AI và không mở đường dẫn bạn nhập.",
    to: "/tra-cuu",
    cta: "Tra cứu",
  },
  {
    icon: <Radar aria-hidden className="size-5" />,
    title: "Ổ dịch lừa đảo",
    body: "Xem các chiến dịch lừa đảo đã được duyệt: diễn biến, thủ thuật, dấu hiệu nhận biết và cách phòng tránh.",
    to: "/o-dich",
    cta: "Xem ổ dịch",
  },
];

const STEPS = [
  { title: "Gửi bằng chứng", body: "Văn bản, ảnh chụp tin nhắn, email hay trang web. Không cần đăng nhập." },
  { title: "AI đọc và phân loại", body: "Trích xuất thực thể đáng ngờ, nhận diện thủ thuật tâm lý và kịch bản." },
  { title: "Đối chiếu dữ liệu", body: "So với chiến dịch đã duyệt và tra Blocklist cho từng số, tài khoản, đường dẫn." },
  { title: "Nhận kết quả có căn cứ", body: "Mức rủi ro, lý do, giới hạn của kết quả và khuyến nghị nên làm gì tiếp." },
];

const FACTS = [
  { value: "Không cần", label: "đăng nhập" },
  { value: "6 ảnh", label: "mỗi lần phân tích" },
  { value: "30 ngày", label: "thời hạn lưu báo cáo" },
  { value: "≥ 5 người", label: "báo cáo mới hiện thống kê khu vực" },
];

export function LandingPage() {
  return (
    <>
      <section aria-labelledby="hero-title" className="relative isolate overflow-hidden border-b border-line">
        <div aria-hidden className="bg-hero-glow absolute inset-0 -z-10" />
        <div aria-hidden className="bg-grid-faint absolute inset-0 -z-10" />
        <Container className="flex min-h-[calc(100dvh-4rem)] flex-col justify-center py-20 sm:py-28 lg:min-h-[720px]">
          <p className="mb-6 inline-flex w-fit items-center gap-2 rounded-full border border-line-strong bg-white/[0.04] px-3 py-1 text-caption font-medium text-muted">
            <ShieldCheck aria-hidden className="size-4 text-brand-pink" />
            Nhận diện lừa đảo dựa trên bằng chứng
          </p>
          <h1 id="hero-title" className="max-w-4xl text-hero font-extrabold tracking-[-0.03em] text-balance">
            Kiểm tra trước khi <span className="whitespace-nowrap text-brand-pink">chuyển tiền.</span>
          </h1>
          <p className="mt-6 max-w-2xl text-body text-muted sm:text-[1.125rem] sm:leading-8">
            AegiScam đọc tin nhắn và ảnh chụp bạn nhận được, chỉ ra dấu hiệu lừa đảo, đối chiếu với các chiến dịch đã
            biết và tra cứu số điện thoại, tài khoản, đường dẫn đáng ngờ.
          </p>
          <div className="mt-10 flex flex-col gap-3 sm:flex-row">
            <ButtonLink to="/phan-tich" size="lg">
              Kiểm tra ngay
              <ArrowRight aria-hidden className="size-4" />
            </ButtonLink>
            <ButtonLink to="/tra-cuu" size="lg" variant="secondary">
              Tra cứu số, tài khoản, đường dẫn
            </ButtonLink>
          </div>
          <dl className="mt-16 grid max-w-3xl grid-cols-2 gap-x-6 gap-y-6 sm:grid-cols-4">
            {FACTS.map((fact) => (
              <div key={fact.label} className="border-l border-line-strong pl-4">
                <dt className="sr-only">{fact.label}</dt>
                <dd className="text-card font-bold text-fg">{fact.value}</dd>
                <dd className="mt-1 text-caption text-subtle">{fact.label}</dd>
              </div>
            ))}
          </dl>
        </Container>
      </section>

      <section aria-labelledby="tinh-nang" className="py-20 sm:py-24">
        <Container>
          <SectionHeading
            id="tinh-nang"
            title="Ba cách AegiScam giúp bạn"
            description="Mỗi khu vực trả lời một câu hỏi: tin nhắn này có đáng ngờ không, số này đã bị báo cáo chưa, và kịch bản này đang lan rộng ra sao."
          />
          <ul className="grid gap-5 md:grid-cols-3">
            {FEATURES.map((feature) => (
              <li key={feature.title}>
                <Card className="flex h-full flex-col transition-colors hover:border-line-strong">
                  <div className="mb-5 grid size-10 place-items-center rounded-control bg-brand-purple/50 text-brand-pink">
                    {feature.icon}
                  </div>
                  <h3 className="text-card font-semibold">{feature.title}</h3>
                  <p className="mt-3 flex-1 text-body-sm text-muted">{feature.body}</p>
                  <ButtonLink to={feature.to} variant="ghost" className="mt-6 -ml-4 w-fit">
                    {feature.cta}
                    <ArrowRight aria-hidden className="size-4" />
                  </ButtonLink>
                </Card>
              </li>
            ))}
          </ul>
        </Container>
      </section>

      <section aria-labelledby="cach-hoat-dong" className="border-y border-line bg-surface/40 py-20 sm:py-24">
        <Container>
          <SectionHeading id="cach-hoat-dong" title="Cách hoạt động" />
          <ol className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {STEPS.map((step, index) => (
              <li key={step.title} className="rounded-card border border-line p-6">
                <span className="text-caption font-bold text-brand-pink">Bước {index + 1}</span>
                <h3 className="mt-3 text-card font-semibold">{step.title}</h3>
                <p className="mt-2 text-body-sm text-muted">{step.body}</p>
              </li>
            ))}
          </ol>
        </Container>
      </section>

      <section aria-labelledby="cam-ket" className="py-20 sm:py-24">
        <Container className="grid gap-10 lg:grid-cols-2 lg:items-center">
          <div>
            <SectionHeading
              id="cam-ket"
              title="Minh bạch về giới hạn"
              description="Kết quả là gợi ý dựa trên bằng chứng bạn gửi. Hãy xác minh qua kênh chính thức trước khi làm theo bất kỳ yêu cầu chuyển tiền nào."
            />
            <div className="flex flex-wrap gap-3">
              <ButtonLink to="/gioi-thieu" variant="secondary">
                <BookOpen aria-hidden className="size-4" />
                Tìm hiểu thêm
              </ButtonLink>
              <ButtonLink to="/quyen-rieng-tu" variant="ghost">
                <Lock aria-hidden className="size-4" />
                Quyền riêng tư và dữ liệu
              </ButtonLink>
            </div>
          </div>
          <ul className="grid gap-3 text-body-sm">
            {[
              "Chưa có trong Blocklist không có nghĩa là an toàn.",
              "Kịch bản mới tiềm năng chỉ là ứng viên cần xem xét, chưa phải chiến dịch đã xác nhận.",
              "Thông tin cá nhân của bạn được che trước khi lưu. Ảnh được giữ trong kho riêng tư.",
              "Dữ liệu chiến dịch và Blocklist hiện là dữ liệu mẫu và luôn có nhãn.",
            ].map((item) => (
              <li key={item} className="flex gap-3 rounded-control border border-line bg-surface/60 px-4 py-3">
                <ShieldCheck aria-hidden className="mt-0.5 size-4 shrink-0 text-brand-pink" />
                <span className="text-muted">{item}</span>
              </li>
            ))}
          </ul>
        </Container>
      </section>
    </>
  );
}
