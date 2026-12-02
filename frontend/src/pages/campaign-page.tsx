import { ArrowLeft, Map as MapIcon } from "lucide-react";
import { useLocation, useParams } from "react-router";

import { EmptyState, ErrorState, LoadingState } from "@/components/feedback/states";
import { sanitizeSearch } from "@/components/outbreaks/filters";
import { CampaignView } from "@/components/outbreaks/campaign-view";
import { ButtonLink } from "@/components/ui/button";
import { PageHeader } from "@/components/ui/layout";
import { useCampaign } from "@/services/queries";

/** Chuỗi query của danh sách mà người dùng vừa rời, lấy từ `location.state` (đặt ở thẻ chiến dịch). */
function readListSearch(state: unknown): string {
  if (typeof state === "object" && state !== null && "listSearch" in state) {
    return sanitizeSearch((state as { listSearch: unknown }).listSearch);
  }
  return "";
}

export function CampaignPage() {
  const { campaignId } = useParams();
  const location = useLocation();
  const campaign = useCampaign(campaignId);
  const backTo = `/o-dich${readListSearch(location.state)}`;

  const backLink = (
    <ButtonLink to={backTo} variant="ghost" className="-ml-3">
      <ArrowLeft aria-hidden className="size-4" />
      Quay lại danh sách Ổ dịch
    </ButtonLink>
  );

  if (campaign.isPending) {
    return (
      <div className="space-y-8">
        {backLink}
        <PageHeader eyebrow="Ổ dịch" title="Chi tiết chiến dịch" />
        <LoadingState title="Đang tải chiến dịch…" />
      </div>
    );
  }

  if (campaign.isError) {
    const notFound = campaign.error.status === 404;
    return (
      <div className="space-y-8">
        {backLink}
        <PageHeader eyebrow="Ổ dịch" title="Chi tiết chiến dịch" />
        {notFound ? (
          <EmptyState
            title="Không tìm thấy chiến dịch"
            description="Chiến dịch này không tồn tại hoặc chưa được công khai. Bạn có thể quay lại danh sách để chọn chiến dịch khác."
            action={
              <ButtonLink to="/o-dich" variant="secondary">
                Về danh sách Ổ dịch
              </ButtonLink>
            }
          />
        ) : (
          <ErrorState
            title="Không tải được chiến dịch"
            description={campaign.error.message}
            onRetry={() => void campaign.refetch()}
          />
        )}
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {backLink}
      <PageHeader
        eyebrow="Ổ dịch"
        title={campaign.data.title}
        actions={
          <ButtonLink to={`/o-dich/ban-do?campaign=${encodeURIComponent(campaign.data.id)}`} variant="secondary">
            <MapIcon aria-hidden className="size-4" />
            Xem trên bản đồ
          </ButtonLink>
        }
      />
      <CampaignView campaign={campaign.data} />
    </div>
  );
}
