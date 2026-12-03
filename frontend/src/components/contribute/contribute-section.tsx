import { CircleCheck, HeartHandshake, RotateCcw } from "lucide-react";
import { useId, useRef, useState, type FormEvent } from "react";
import { Link } from "react-router";

import { InlineAlert } from "@/components/analysis/inline-alert";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/layout";
import { listRegions, type Region } from "@/data/regions";
import { cn } from "@/lib/cn";
import { getOrCreateReporterToken } from "@/lib/reporter-token";
import { ApiError } from "@/services/api";
import { useContribute, type ContributeRequest } from "@/services/queries";

import {
  ALREADY_CONTRIBUTED_TEXT,
  AUDIENCE_GROUP_LABEL,
  AUDIENCE_GROUPS,
  CONTRIBUTE_HEADING,
  DECLINED_TEXT,
  NOT_READY_TEXT,
  RECEIVED_TEXT,
  REPORT_GONE_TEXT,
  STATS_CONSENT_LABEL,
  STATS_CONSENT_NEEDS_REGION_TEXT,
  type AudienceGroup,
} from "./labels";

const REGION_OPTIONS = listRegions();

const SELECT_CLASS = cn(
  "h-12 w-full rounded-control border border-line-strong bg-surface px-4 text-body-sm text-fg",
  "focus-visible:outline-2 focus-visible:outline-offset-2",
);

interface Outcome {
  kind: "received" | "declined" | "duplicate" | "other";
  message: string;
}

interface ErrorView {
  message: string;
  canRetry: boolean;
}

function describeError(error: ApiError): ErrorView {
  if (error.status === 409 && error.code === "report_not_ready") return { message: NOT_READY_TEXT, canRetry: true };
  if (error.status === 404) return { message: REPORT_GONE_TEXT, canRetry: false };
  if (error.status === 0 || error.status === 429 || error.status >= 500 || error.code === "unexpected_response") {
    return { message: error.message, canRetry: true };
  }
  // 422 validation_error (ví dụ region_code sai) và các lỗi 4xx khác: hiển thị thông điệp của máy chủ.
  return { message: error.message, canRetry: false };
}

function regionLabel(region: Region): string {
  return region.aliases.length > 0 ? `${region.name} (đã sáp nhập ${region.aliases.join(", ")})` : region.name;
}

function OutcomeNotice({ outcome }: { outcome: Outcome }) {
  return (
    <div role="status" className="flex items-start gap-3 rounded-control border border-line-strong bg-white/[0.04] px-4 py-3">
      <CircleCheck aria-hidden className="mt-0.5 size-5 shrink-0 text-risk-low" />
      <p className="text-body-sm">{outcome.message}</p>
    </div>
  );
}

/**
 * Khối "Đóng góp ẩn danh" ở cuối trang kết quả (T-12). Chỉ gắn khi báo cáo `completed` và không phải stub.
 * Độc lập với phân tích: từ chối hay lỗi ở đây không đổi gì ở kết quả. Không hỏi GPS, địa chỉ, phường/xã.
 */
export function ContributeSection({ reportId }: { reportId: string }) {
  const uid = useId();
  const headingId = `${uid}-heading`;
  const formId = `${uid}-form`;
  const regionId = `${uid}-region`;
  const audienceId = `${uid}-audience`;
  const statsId = `${uid}-stats`;
  const statsDescId = `${uid}-stats-desc`;
  const statsReasonId = `${uid}-stats-reason`;
  const { mutateAsync, isPending } = useContribute(reportId);

  const [accepting, setAccepting] = useState(false);
  const [regionCode, setRegionCode] = useState("");
  const [audience, setAudience] = useState<AudienceGroup | "">("");
  const [statsConsent, setStatsConsent] = useState(false);
  const [outcome, setOutcome] = useState<Outcome | null>(null);
  const [error, setError] = useState<ErrorView | null>(null);
  const lastRequest = useRef<ContributeRequest | null>(null);

  async function submit(body: ContributeRequest) {
    lastRequest.current = body;
    setError(null);
    try {
      const response = await mutateAsync(body);
      if (response.status === "received") setOutcome({ kind: "received", message: response.message || RECEIVED_TEXT });
      else if (response.status === "declined") setOutcome({ kind: "declined", message: DECLINED_TEXT });
      else setOutcome({ kind: "other", message: response.message });
    } catch (caught) {
      const apiError =
        caught instanceof ApiError ? caught : new ApiError("network_error", "Không gửi được đóng góp. Thử lại sau.", 0);
      if (apiError.status === 409 && apiError.code === "already_contributed") {
        setOutcome({ kind: "duplicate", message: ALREADY_CONTRIBUTED_TEXT });
        return;
      }
      setError(describeError(apiError));
    }
  }

  function decline() {
    if (isPending) return;
    void submit({
      consent: false,
      region_code: null,
      audience_group: null,
      stats_consent: false,
    });
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (isPending) return;
    const body: ContributeRequest = {
      consent: true,
      region_code: regionCode || null,
      audience_group: audience || null,
      stats_consent: false,
    };
    // Mã ẩn danh chỉ được tạo tại đây: người dùng đã đồng ý đóng góp, chọn tỉnh/thành và bật ô thống kê riêng.
    if (statsConsent && regionCode) {
      const token = getOrCreateReporterToken();
      // Trình duyệt không có nguồn ngẫu nhiên an toàn thì không gửi lời đồng ý thống kê (không thể tạo mã).
      if (token) {
        body.stats_consent = true;
        body.reporter_token = token;
      }
    }
    void submit(body);
  }

  function changeRegion(code: string) {
    setRegionCode(code);
    // Ô thống kê chỉ dùng được khi đã chọn tỉnh/thành: bỏ chọn tỉnh thì tự tắt ô.
    if (!code) setStatsConsent(false);
  }

  function retry() {
    const body = lastRequest.current;
    if (body && !isPending) void submit(body);
  }

  return (
    <Card role="region" aria-labelledby={headingId} className="space-y-5">
      <div className="flex items-start gap-3">
        <HeartHandshake aria-hidden className="mt-1 size-6 shrink-0 text-brand-pink" />
        <div className="min-w-0">
          <h2 id={headingId} className="text-card font-semibold">
            {CONTRIBUTE_HEADING}
          </h2>
          <p className="mt-1 text-body-sm text-muted">
            Không bắt buộc. Đóng góp giúp nhận diện các kịch bản lừa đảo đang lan rộng. Kết quả phân tích của bạn không phụ
            thuộc vào lựa chọn này.
          </p>
        </div>
      </div>

      {outcome ? (
        <OutcomeNotice outcome={outcome} />
      ) : (
        <>
          <ul className="list-disc space-y-1.5 pl-5 text-body-sm text-muted">
            <li>
              <span className="font-semibold text-fg">Từ chối không ảnh hưởng</span> tới kết quả bạn đang xem.
            </li>
            <li>
              Nếu đồng ý, hệ thống chỉ lưu bản tóm tắt đã che thông tin cá nhân, nhóm kịch bản, số điện thoại, tài khoản và
              đường dẫn của kẻ lừa đảo (đã chuẩn hóa), cùng tỉnh/thành và nhóm đối tượng nếu bạn chọn.
            </li>
            <li>Không lưu ảnh gốc và không lưu văn bản gốc bạn đã gửi.</li>
            <li>
              Dữ liệu chưa được xác minh, không công khai và không tự tạo chiến dịch mới. Mỗi báo cáo chỉ đóng góp được
              một lần.
            </li>
            <li>
              Mặc định đóng góp <span className="font-semibold text-fg">không dùng cho thống kê công khai</span>. Chỉ khi
              bạn bật thêm ô thống kê riêng ở bước sau (kèm tỉnh/thành) thì đóng góp mới có thể được tính vào thống kê tổng
              hợp theo chiến dịch và tỉnh/thành.
            </li>
          </ul>
          <p className="text-caption text-subtle">
            Chi tiết ở trang{" "}
            <Link
              to="/quyen-rieng-tu#dong-gop"
              target="_blank"
              rel="noopener"
              className="font-semibold text-fg underline underline-offset-4"
            >
              Quyền riêng tư và dữ liệu
            </Link>
            .
          </p>

          <div className="grid gap-3 sm:grid-cols-2">
            <Button
              variant="secondary"
              aria-expanded={accepting}
              aria-controls={formId}
              disabled={isPending}
              onClick={() => setAccepting(true)}
              className={cn("h-12", accepting && "border-brand-pink bg-brand-pink/15")}
            >
              Đồng ý đóng góp
            </Button>
            <Button variant="secondary" disabled={isPending} onClick={decline} className="h-12">
              Không, cảm ơn
            </Button>
          </div>

          {accepting ? (
            <form id={formId} onSubmit={handleSubmit} className="space-y-4 rounded-control border border-line p-4">
              <p className="text-body-sm text-muted">
                Mọi ô dưới đây đều tùy chọn. Hệ thống chỉ hỏi tỉnh/thành, không hỏi vị trí hiện tại, địa chỉ hay phường, xã.
              </p>
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-2">
                  <label htmlFor={regionId} className="block text-body-sm font-semibold">
                    Tỉnh/thành (tùy chọn)
                  </label>
                  <select
                    id={regionId}
                    value={regionCode}
                    onChange={(event) => changeRegion(event.target.value)}
                    className={SELECT_CLASS}
                  >
                    <option value="">Không chọn</option>
                    {REGION_OPTIONS.map((region) => (
                      <option key={region.code} value={region.code}>
                        {regionLabel(region)}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="space-y-2">
                  <label htmlFor={audienceId} className="block text-body-sm font-semibold">
                    Nhóm đối tượng (tùy chọn)
                  </label>
                  <select
                    id={audienceId}
                    value={audience}
                    onChange={(event) => setAudience(event.target.value as AudienceGroup | "")}
                    className={SELECT_CLASS}
                  >
                    <option value="">Không chọn</option>
                    {AUDIENCE_GROUPS.map((group) => (
                      <option key={group} value={group}>
                        {AUDIENCE_GROUP_LABEL[group]}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <div className="rounded-control border border-line bg-white/[0.03] p-4">
                <div className="flex items-start gap-3">
                  <input
                    id={statsId}
                    type="checkbox"
                    checked={statsConsent}
                    disabled={!regionCode}
                    onChange={(event) => setStatsConsent(event.target.checked)}
                    aria-describedby={regionCode ? statsDescId : `${statsDescId} ${statsReasonId}`}
                    className="mt-0.5 size-5 shrink-0 accent-brand-pink disabled:cursor-not-allowed disabled:opacity-60"
                  />
                  <div className="min-w-0 space-y-2">
                    <label htmlFor={statsId} className="block text-body-sm font-semibold">
                      {STATS_CONSENT_LABEL}
                    </label>
                    <p id={statsDescId} className="text-caption text-muted">
                      Số liệu chỉ hiện khi có ít nhất 5 người báo cáo khác nhau. Số người được ước tính theo thiết bị, qua
                      một mã ngẫu nhiên lưu trên thiết bị này; mã này không phải tài khoản và hệ thống không thu GPS hay
                      địa chỉ. Bạn có thể xóa mã trong phần Quyền riêng tư. Không bật ô này thì đóng góp không được dùng
                      cho thống kê công khai.
                    </p>
                    {!regionCode ? (
                      <p id={statsReasonId} className="text-caption font-semibold text-fg">
                        {STATS_CONSENT_NEEDS_REGION_TEXT}
                      </p>
                    ) : null}
                  </div>
                </div>
              </div>
              <Button type="submit" size="lg" disabled={isPending} className="w-full sm:w-auto">
                Gửi đóng góp
              </Button>
            </form>
          ) : null}

          {isPending ? (
            <p role="status" className="text-body-sm text-muted">
              Đang gửi…
            </p>
          ) : null}

          {error ? (
            <InlineAlert>
              <p>{error.message}</p>
              {error.canRetry ? (
                <Button variant="secondary" className="mt-3 h-9" onClick={retry} disabled={isPending}>
                  <RotateCcw aria-hidden className="size-4" />
                  Thử lại
                </Button>
              ) : null}
            </InlineAlert>
          ) : null}
        </>
      )}
    </Card>
  );
}
