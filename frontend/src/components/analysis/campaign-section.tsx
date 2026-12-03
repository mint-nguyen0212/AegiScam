import { Card } from "@/components/ui/layout";
import type { Schemas } from "@/services/api";

type CampaignMatch = Schemas["CampaignMatch"];

function PointList({ title, items }: { title: string; items: readonly string[] | undefined }) {
  if (!items || items.length === 0) return null;
  return (
    <div>
      <h4 className="text-caption font-semibold text-subtle">{title}</h4>
      <ul className="mt-1 list-disc space-y-1 pl-5 text-body-sm">
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </div>
  );
}

/** Chiến dịch đã ghi nhận có nội dung giống. Không có liên kết: trang chi tiết chiến dịch thuộc T-11. */
export function CampaignSection({ campaigns }: { campaigns: readonly CampaignMatch[] }) {
  if (campaigns.length === 0) return null;
  return (
    <Card className="space-y-4">
      <h2 className="text-card font-semibold">Chiến dịch đã ghi nhận có liên quan</h2>
      <ul className="space-y-4">
        {campaigns.map((campaign) => (
          <li key={campaign.campaign_id} className="space-y-3 rounded-control border border-line bg-surface-raised/60 p-4">
            <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
              <h3 className="text-body font-semibold">{campaign.title}</h3>
              {campaign.similarity != null ? (
                <p className="text-caption text-muted">
                  Độ giống nội dung: <strong className="text-fg">{Math.round(campaign.similarity * 100)}%</strong>
                </p>
              ) : null}
            </div>
            <PointList title="Căn cứ khớp" items={campaign.match_basis} />
            <PointList title="Điểm giống" items={campaign.shared_points} />
            <PointList title="Điểm khác" items={campaign.different_points} />
          </li>
        ))}
      </ul>
      <p className="text-caption text-subtle">
        Độ giống là ước lượng của hệ thống khi so nội dung với chiến dịch, không phải xác suất đây là lừa đảo.
      </p>
    </Card>
  );
}
