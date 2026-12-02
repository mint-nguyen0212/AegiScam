import { useState } from "react";
import { useSearchParams } from "react-router";
import { EmptyState, ErrorState, LoadingState } from "@/components/feedback/states";
import { describeLookupError } from "@/components/lookup/lookup-errors";
import { getLookupConfig, isLookupType, type LookupType } from "@/components/lookup/lookup-config";
import { LookupForm } from "@/components/lookup/lookup-form";
import { LookupResult } from "@/components/lookup/lookup-result";
import { validateLookupValue } from "@/components/lookup/validation";
import { Card, PageHeader } from "@/components/ui/layout";
import { useBlocklistLookup, type BlocklistLookupQuery } from "@/services/queries";

/** Đọc `?type=&value=` từ URL. Chỉ trả truy vấn khi đủ tham số và qua kiểm tra client (không tự tra giá trị sai). */
function readParams(searchParams: URLSearchParams): { type: LookupType; value: string } | null {
  const type = searchParams.get("type");
  const value = searchParams.get("value")?.trim() ?? "";
  return isLookupType(type) && value ? { type, value } : null;
}

export function LookupPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const fromUrl = readParams(searchParams);
  const submitted: BlocklistLookupQuery | null =
    fromUrl && validateLookupValue(fromUrl.type, fromUrl.value) === null ? fromUrl : null;

  const [type, setType] = useState<LookupType>(fromUrl?.type ?? "url");
  const [value, setValue] = useState(fromUrl?.value ?? "");
  const [clientError, setClientError] = useState<string | null>(() =>
    fromUrl ? validateLookupValue(fromUrl.type, fromUrl.value) : null,
  );

  // Khi URL đổi (nút Back/Forward, hoặc gửi form), đưa ô nhập về đúng giá trị của URL.
  const urlKey = fromUrl ? `${fromUrl.type}\n${fromUrl.value}` : "";
  const [syncedKey, setSyncedKey] = useState(urlKey);
  if (urlKey !== syncedKey) {
    setSyncedKey(urlKey);
    if (fromUrl) {
      setType(fromUrl.type);
      setValue(fromUrl.value);
    }
    setClientError(fromUrl ? validateLookupValue(fromUrl.type, fromUrl.value) : null);
  }

  const lookup = useBlocklistLookup(submitted);
  const fetching = Boolean(submitted) && lookup.isFetching;
  const errorView = submitted && !fetching && lookup.isError ? describeLookupError(lookup.error) : null;
  const fieldError = clientError ?? (errorView?.kind === "field" ? errorView.description : null);

  function resetResult() {
    setClientError(null);
    if (searchParams.size > 0) setSearchParams({}, { replace: true });
  }

  function handleSubmit() {
    const trimmed = value.trim();
    const problem = validateLookupValue(type, trimmed);
    if (problem) {
      setClientError(problem);
      return;
    }
    setClientError(null);
    if (submitted && submitted.type === type && submitted.value === trimmed) {
      void lookup.refetch();
    } else {
      setSearchParams({ type, value: trimmed });
    }
  }

  let content;
  if (fetching) {
    content = <LoadingState title="Đang tra cứu…" description="Hệ thống đang đối chiếu với dữ liệu Blocklist." />;
  } else if (errorView?.kind === "retry") {
    content = (
      <ErrorState
        title={errorView.title}
        description={errorView.description}
        onRetry={() => void lookup.refetch()}
      />
    );
  } else if (submitted && lookup.data) {
    content = <LookupResult data={lookup.data} />;
  } else {
    content = (
      <EmptyState
        title="Chưa có kết quả"
        description={`Chọn loại, nhập giá trị rồi bấm Tra cứu. Ví dụ định dạng: ${getLookupConfig(type).examples.join(", ")}.`}
      />
    );
  }

  return (
    <div className="space-y-10">
      <PageHeader
        eyebrow="Tra cứu"
        title="Tra cứu Blocklist"
        description="Kiểm tra một đường link, số điện thoại hoặc số tài khoản đã có người báo cáo hay chưa. Không cần đăng nhập."
      />
      <div className="mx-auto w-full max-w-3xl space-y-8">
        <Card>
          <LookupForm
            type={type}
            value={value}
            error={fieldError}
            busy={fetching}
            onTypeChange={(next) => {
              setType(next);
              resetResult();
            }}
            onValueChange={(next) => {
              setValue(next);
              resetResult();
            }}
            onSubmit={handleSubmit}
          />
        </Card>
        <div aria-live="polite" aria-label="Kết quả tra cứu">
          {content}
        </div>
      </div>
    </div>
  );
}
