import { useId } from "react";

import { cn } from "@/lib/cn";
import type { OutbreakMapPeriod } from "@/services/queries";

import { MAP_PERIOD_OPTIONS } from "./labels";

export interface CampaignOption {
  id: string;
  title: string;
}

interface MapControlsProps {
  campaigns: readonly CampaignOption[];
  campaignId: string;
  period: OutbreakMapPeriod;
  onCampaignChange: (id: string) => void;
  onPeriodChange: (period: OutbreakMapPeriod) => void;
}

/** Ô chọn chiến dịch (select có nhãn) và nhóm radio chọn kỳ. Radio gốc nên có sẵn phím mũi tên. */
export function MapControls({ campaigns, campaignId, period, onCampaignChange, onPeriodChange }: MapControlsProps) {
  const uid = useId();
  const selectId = `${uid}-campaign`;
  const name = `${uid}-period`;
  return (
    <section
      aria-label="Bộ lọc bản đồ"
      className="grid gap-4 rounded-card border border-line bg-surface/80 p-4 sm:p-5 lg:grid-cols-[minmax(0,1fr)_auto] lg:items-end"
    >
      <div className="min-w-0 space-y-1.5">
        <label htmlFor={selectId} className="block text-caption font-semibold text-muted">
          Chiến dịch
        </label>
        <select
          id={selectId}
          value={campaignId}
          onChange={(event) => onCampaignChange(event.target.value)}
          className="h-11 w-full rounded-control border border-line-strong bg-surface px-3 text-body-sm text-fg focus-visible:outline-2 focus-visible:outline-offset-2"
        >
          {campaigns.map((campaign) => (
            <option key={campaign.id} value={campaign.id}>
              {campaign.title}
            </option>
          ))}
        </select>
      </div>
      <fieldset className="min-w-0 space-y-1.5">
        <legend className="block text-caption font-semibold text-muted">Khoảng thời gian</legend>
        <div className="flex flex-wrap gap-2">
          {MAP_PERIOD_OPTIONS.map((option) => {
            const id = `${name}-${option.value}`;
            return (
              <div key={option.value}>
                <input
                  id={id}
                  type="radio"
                  name={name}
                  value={option.value}
                  checked={period === option.value}
                  onChange={() => onPeriodChange(option.value)}
                  className="peer sr-only"
                />
                <label
                  htmlFor={id}
                  className={cn(
                    "inline-flex h-11 cursor-pointer items-center rounded-control border border-line-strong px-4 text-body-sm font-semibold text-muted transition-colors",
                    "hover:bg-white/[0.06] hover:text-fg",
                    "peer-checked:border-brand-pink peer-checked:bg-brand-pink/15 peer-checked:text-fg",
                    "peer-focus-visible:outline-2 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-brand-pink",
                  )}
                >
                  {option.label}
                </label>
              </div>
            );
          })}
        </div>
      </fieldset>
    </section>
  );
}
