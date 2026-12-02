import { Link } from "react-router";

import { ENTITY_TYPE_LABEL } from "@/components/analysis/labels";
import type { CampaignDetail } from "@/services/queries";

import { lookupHref, lookupTypeFor } from "./entity-lookup";

type RelatedEntity = NonNullable<CampaignDetail["related_entities"]>[number];

/**
 * Thực thể liên quan hiển thị dạng chữ thuần trong `<code>`. TUYỆT ĐỐI không tạo `<a>` tới URL ngoài và không
 * tự mở (kiro.md §4 mục 9, §13). Chỉ có liên kết nội bộ "Tra cứu" sang trang Tra cứu Blocklist.
 */
export function RelatedEntities({ entities }: { entities: readonly RelatedEntity[] }) {
  return (
    <ul className="divide-y divide-line">
      {entities.map((entity) => {
        const lookupType = lookupTypeFor(entity.type);
        const label = ENTITY_TYPE_LABEL[entity.type];
        return (
          <li
            key={`${entity.type}:${entity.normalized_value}`}
            className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 py-3 first:pt-0 last:pb-0"
          >
            <div className="min-w-0">
              <p className="text-caption text-subtle">{label}</p>
              <p>
                <code className="font-sans text-body font-semibold break-all text-fg">{entity.normalized_value}</code>
              </p>
            </div>
            {lookupType ? (
              <Link
                to={lookupHref(lookupType, entity.normalized_value)}
                aria-label={`Tra cứu ${label.toLowerCase()} ${entity.normalized_value} trong Blocklist`}
                className="shrink-0 rounded-control border border-line-strong px-3 py-1.5 text-body-sm font-semibold hover:bg-white/[0.08]"
              >
                Tra cứu
              </Link>
            ) : null}
          </li>
        );
      })}
    </ul>
  );
}
