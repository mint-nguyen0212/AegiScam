import { useId, type ReactNode } from "react";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/cn";

import type { OutbreakFilters } from "./filters";
import {
  AUDIENCE_LABEL,
  AUDIENCE_OPTIONS,
  PERIOD_OPTIONS,
  SCENARIO_LABEL,
  SCENARIO_OPTIONS,
  type AudienceGroup,
  type OutbreakPeriod,
  type ScenarioFamily,
} from "./labels";

const ALL = "";

const selectClasses = cn(
  "h-11 w-full rounded-control border border-line-strong bg-surface px-3 text-body-sm text-fg",
  "focus-visible:outline-2 focus-visible:outline-offset-2",
);

function Field({ label, id, children }: { label: string; id: string; children: ReactNode }) {
  return (
    <div className="min-w-0 space-y-1.5">
      <label htmlFor={id} className="block text-caption font-semibold text-muted">
        {label}
      </label>
      {children}
    </div>
  );
}

interface OutbreakFiltersBarProps {
  filters: OutbreakFilters;
  /** Có bộ lọc nào khác mặc định không. */
  active: boolean;
  onChange: (patch: Partial<Pick<OutbreakFilters, "period" | "scenario" | "group">>) => void;
  onReset: () => void;
}

export function OutbreakFiltersBar({ filters, active, onChange, onReset }: OutbreakFiltersBarProps) {
  const uid = useId();
  return (
    <section aria-label="Bộ lọc Ổ dịch" className="rounded-card border border-line bg-surface/80 p-4 sm:p-5">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-[repeat(3,minmax(0,1fr))_auto] lg:items-end">
        <Field label="Khoảng thời gian" id={`${uid}-period`}>
          <select
            id={`${uid}-period`}
            className={selectClasses}
            value={filters.period}
            onChange={(event) => onChange({ period: event.target.value as OutbreakPeriod })}
          >
            {PERIOD_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Kịch bản lừa đảo" id={`${uid}-scenario`}>
          <select
            id={`${uid}-scenario`}
            className={selectClasses}
            value={filters.scenario ?? ALL}
            onChange={(event) =>
              onChange({ scenario: event.target.value === ALL ? null : (event.target.value as ScenarioFamily) })
            }
          >
            <option value={ALL}>Tất cả kịch bản</option>
            {SCENARIO_OPTIONS.map((value) => (
              <option key={value} value={value}>
                {SCENARIO_LABEL[value]}
              </option>
            ))}
          </select>
        </Field>
        <Field label="Nhóm đối tượng" id={`${uid}-group`}>
          <select
            id={`${uid}-group`}
            className={selectClasses}
            value={filters.group ?? ALL}
            onChange={(event) =>
              onChange({ group: event.target.value === ALL ? null : (event.target.value as AudienceGroup) })
            }
          >
            <option value={ALL}>Tất cả nhóm đối tượng</option>
            {AUDIENCE_OPTIONS.map((value) => (
              <option key={value} value={value}>
                {AUDIENCE_LABEL[value]}
              </option>
            ))}
          </select>
        </Field>
        {active ? (
          <Button variant="ghost" onClick={onReset} className="sm:col-span-2 lg:col-span-1">
            Xóa bộ lọc
          </Button>
        ) : null}
      </div>
    </section>
  );
}
