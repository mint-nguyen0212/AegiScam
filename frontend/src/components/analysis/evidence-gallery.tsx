import { ImageOff } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/layout";
import type { Schemas } from "@/services/api";

import { imageEvidenceAnchorId } from "./anchors";

type EvidenceView = Schemas["EvidenceView"];

function Thumbnail({ evidence, number, onRefresh }: { evidence: EvidenceView; number: number; onRefresh?: () => void }) {
  const [failed, setFailed] = useState(false);
  const url = evidence.signed_url;

  if (!url || failed) {
    return (
      <div className="flex aspect-square flex-col items-center justify-center gap-2 rounded-control border border-line bg-white/[0.03] p-2 text-center">
        <ImageOff aria-hidden className="size-6 text-subtle" />
        <p className="text-caption text-subtle">Ảnh {number} chưa hiển thị được</p>
        {onRefresh ? (
          <Button
            variant="ghost"
            className="h-7 px-2 text-caption"
            onClick={() => {
              setFailed(false);
              onRefresh();
            }}
          >
            Tải lại ảnh
          </Button>
        ) : null}
      </div>
    );
  }
  return (
    <img
      src={url}
      alt={`Ảnh bằng chứng ${number} bạn đã gửi`}
      loading="lazy"
      onError={() => setFailed(true)}
      className="aspect-square w-full rounded-control border border-line object-cover"
    />
  );
}

/**
 * Ảnh thu nhỏ của các evidence loại ảnh, lấy qua signed URL (TTL 300 giây, D7). Khi liên kết hết hạn,
 * `onRefresh` tải lại báo cáo để lấy liên kết mới.
 */
export function EvidenceGallery({ evidences, onRefresh }: { evidences: readonly EvidenceView[]; onRefresh?: () => void }) {
  const images = [...evidences].filter((item) => item.kind === "image").sort((a, b) => a.order - b.order);
  if (images.length === 0) return null;
  return (
    <Card className="space-y-3 p-5">
      <h2 className="text-card font-semibold">Ảnh đã gửi ({images.length})</h2>
      <ul className="grid grid-cols-3 gap-2 lg:grid-cols-2">
        {images.map((evidence, index) => (
          <li key={evidence.evidence_id} id={imageEvidenceAnchorId(evidence.evidence_id)} className="scroll-mt-24">
            <Thumbnail evidence={evidence} number={index + 1} onRefresh={onRefresh} />
          </li>
        ))}
      </ul>
      <p className="text-caption text-subtle">Liên kết ảnh chỉ có hiệu lực 5 phút. Ảnh gốc được lưu trong kho riêng tư.</p>
    </Card>
  );
}
