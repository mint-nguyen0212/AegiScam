import { Info, ShieldAlert } from "lucide-react";
import type { ReactNode } from "react";

import { SampleDataBadge } from "@/components/feedback/badges";
import { ButtonLink } from "@/components/ui/button";
import { Card } from "@/components/ui/layout";
import type { CampaignDetail } from "@/services/queries";

import { AUDIENCE_LABEL, CAMPAIGN_NOTE, formatDate, SCENARIO_LABEL } from "./labels";
import { RelatedEntities } from "./related-entities";
import { ReportCount } from "./report-count";
import { Tag } from "./tag";
import { Timeline } from "./timeline";

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <Card className="space-y-4">
      <h2 className="text-card font-bold">{title}</h2>
      {children}
    </Card>
  );
}

function BulletList({ items }: { items: readonly string[] }) {
  return (
    <ul className="list-disc space-y-2 pl-5 text-body text-muted marker:text-subtle">
      {items.map((item, index) => (
        <li key={`${index}:${item}`}>{item}</li>
      ))}
    </ul>
  );
}

/** Nội dung chi tiết một chiến dịch đã duyệt. Phần nào rỗng thì ẩn, không bịa nội dung thay thế. */
export function CampaignView({ campaign }: { campaign: CampaignDetail }) {
  const audiences = campaign.audience_groups ?? [];
  const tactics = campaign.psychological_tactics ?? [];
  const indicators = campaign.indicators ?? [];
  const timeline = campaign.timeline ?? [];
  const snippets = campaign.sample_snippets_masked ?? [];
  const entities = campaign.related_entities ?? [];
  const variants = campaign.variants ?? [];
  const first = formatDate(campaign.first_seen);
  const last = formatDate(campaign.last_seen);

  return (
    <div className="space-y-6">
      <Card className="space-y-5">
        <div className="flex flex-wrap items-center gap-2">
          <Tag>{SCENARIO_LABEL[campaign.scenario_family]}</Tag>
          {campaign.is_sample ? <SampleDataBadge /> : null}
        </div>

        <dl className="grid gap-4 text-body-sm sm:grid-cols-2">
          <div>
            <dt className="text-caption text-subtle">Thời gian ghi nhận</dt>
            <dd className="font-semibold">
              <time dateTime={campaign.first_seen}>{first}</time> đến <time dateTime={campaign.last_seen}>{last}</time>
            </dd>
          </div>
          <div>
            <dt className="text-caption text-subtle">Số lượt báo cáo</dt>
            <dd className="font-semibold">
              <ReportCount
                reportCount={campaign.report_count}
                countHidden={campaign.count_hidden}
                span={`từ ${first} đến ${last}`}
              />
            </dd>
          </div>
          {audiences.length > 0 ? (
            <div className="sm:col-span-2">
              <dt className="text-caption text-subtle">Nhóm đối tượng thường gặp</dt>
              <dd className="mt-1 flex flex-wrap gap-2">
                {audiences.map((group) => (
                  <Tag key={group}>{AUDIENCE_LABEL[group]}</Tag>
                ))}
              </dd>
            </div>
          ) : null}
        </dl>

        {campaign.period_note ? (
          <p className="flex items-start gap-2 text-body-sm text-muted">
            <Info aria-hidden className="mt-0.5 size-4 shrink-0" />
            <span>{campaign.period_note}</span>
          </p>
        ) : null}

        <div>
          <h2 className="text-card font-bold">Tóm tắt</h2>
          <p className="mt-2 text-body text-muted">{campaign.summary}</p>
        </div>
      </Card>

      {timeline.length > 0 ? (
        <Section title="Diễn biến theo thời gian">
          <Timeline events={timeline} />
        </Section>
      ) : null}

      {tactics.length > 0 || indicators.length > 0 ? (
        <div className="grid gap-6 lg:grid-cols-2">
          {tactics.length > 0 ? (
            <Section title="Thủ thuật tâm lý">
              <BulletList items={tactics} />
            </Section>
          ) : null}
          {indicators.length > 0 ? (
            <Section title="Dấu hiệu nhận diện">
              <BulletList items={indicators} />
            </Section>
          ) : null}
        </div>
      ) : null}

      {snippets.length > 0 ? (
        <Section title="Đoạn mẫu">
          <div className="space-y-3">
            {snippets.map((snippet, index) => (
              <blockquote
                key={`${index}:${snippet}`}
                className="rounded-control border-l-4 border-brand-purple bg-white/[0.04] px-4 py-3 text-body text-fg"
              >
                {snippet}
              </blockquote>
            ))}
          </div>
          <p className="text-caption text-subtle">Đoạn mẫu đã được che thông tin cá nhân trước khi hiển thị.</p>
        </Section>
      ) : null}

      {entities.length > 0 ? (
        <Section title="Thực thể liên quan">
          <p className="text-body-sm text-muted">
            Chỉ hiển thị dạng chữ, hệ thống không mở các đường link này. Bạn có thể đối chiếu từng mục với Blocklist.
          </p>
          <RelatedEntities entities={entities} />
        </Section>
      ) : null}

      {variants.length > 0 ? (
        <Section title="Biến thể liên quan">
          <BulletList items={variants} />
        </Section>
      ) : null}

      <Card className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-start gap-3">
          <ShieldAlert aria-hidden className="mt-0.5 size-5 shrink-0 text-brand-pink" />
          <p className="text-body-sm text-muted">{CAMPAIGN_NOTE}</p>
        </div>
        <ButtonLink to="/phan-tich" className="shrink-0">
          Kiểm tra nội dung của bạn
        </ButtonLink>
      </Card>
    </div>
  );
}
