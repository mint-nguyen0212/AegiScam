import { Link } from "react-router";

import { Logo } from "@/components/brand/logo";
import { Disclaimer } from "@/components/feedback/notices";
import { Container } from "@/components/ui/layout";

import { FOOTER_NAV } from "./navigation";

export function SiteFooter() {
  return (
    <footer className="mt-auto border-t border-line bg-black">
      <Container className="flex flex-col gap-8 py-10 md:flex-row md:items-start md:justify-between">
        <div className="max-w-sm space-y-3">
          <Logo />
          <p className="text-body-sm text-muted">
            Nhận diện dấu hiệu lừa đảo từ bằng chứng, tra cứu Blocklist và theo dõi các chiến dịch lừa đảo.
          </p>
          <Disclaimer />
        </div>
        <nav aria-label="Liên kết chân trang">
          <ul className="flex flex-col gap-3 text-body-sm">
            {FOOTER_NAV.map((item) => (
              <li key={item.to}>
                <Link to={item.to} className="text-muted transition-colors hover:text-fg">
                  {item.label}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
      </Container>
      <div className="border-t border-line">
        <Container className="py-5 text-caption text-subtle">
          Dự án dự thi MoMo Tech Contest 2026. Dữ liệu chiến dịch và Blocklist hiện là dữ liệu mẫu.
        </Container>
      </div>
    </footer>
  );
}
