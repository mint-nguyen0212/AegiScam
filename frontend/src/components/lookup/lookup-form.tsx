import { Search } from "lucide-react";
import { useId, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/cn";
import { getLookupConfig, LOOKUP_TYPES, type LookupType } from "./lookup-config";
import { LOOKUP_VALUE_MAX_LENGTH } from "./validation";

interface LookupFormProps {
  type: LookupType;
  value: string;
  /** Thông báo lỗi của giá trị nhập (client hoặc 422 từ backend). */
  error: string | null;
  busy: boolean;
  onTypeChange: (type: LookupType) => void;
  onValueChange: (value: string) => void;
  onSubmit: () => void;
}

export function LookupForm({ type, value, error, busy, onTypeChange, onValueChange, onSubmit }: LookupFormProps) {
  const uid = useId();
  const inputId = `${uid}-value`;
  const errorId = `${uid}-error`;
  const helpId = `${uid}-help`;
  const config = getLookupConfig(type);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!busy && value.trim()) onSubmit();
  }

  return (
    <form noValidate onSubmit={handleSubmit} className="space-y-6" aria-label="Tra cứu Blocklist">
      <fieldset className="space-y-3">
        <legend className="text-body-sm font-semibold">Bạn muốn tra cứu gì?</legend>
        <div className="grid gap-2 sm:grid-cols-3">
          {LOOKUP_TYPES.map((item) => (
            <label
              key={item.type}
              className={cn(
                "flex min-h-11 cursor-pointer items-center justify-center rounded-control border px-4 py-2",
                "text-body-sm font-semibold transition-colors",
                "border-line-strong bg-white/[0.03] text-muted hover:bg-white/[0.08]",
                "has-[:checked]:border-brand-pink has-[:checked]:bg-brand-pink/15 has-[:checked]:text-fg",
                "has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-brand-pink",
              )}
            >
              <input
                type="radio"
                name={`${uid}-type`}
                value={item.type}
                checked={type === item.type}
                onChange={() => onTypeChange(item.type)}
                className="sr-only"
              />
              {item.optionLabel}
            </label>
          ))}
        </div>
      </fieldset>

      <div className="space-y-2">
        <label htmlFor={inputId} className="block text-body-sm font-semibold">
          {config.inputLabel}
        </label>
        <div className="flex flex-col gap-3 sm:flex-row">
          <input
            id={inputId}
            type="text"
            value={value}
            onChange={(event) => onValueChange(event.target.value)}
            placeholder={config.placeholder}
            inputMode={config.inputMode}
            maxLength={LOOKUP_VALUE_MAX_LENGTH}
            autoComplete="off"
            autoCapitalize="none"
            spellCheck={false}
            aria-invalid={error ? true : undefined}
            aria-describedby={error ? `${errorId} ${helpId}` : helpId}
            className={cn(
              "h-12 w-full min-w-0 shrink-0 rounded-control sm:flex-1 sm:shrink border bg-surface px-4 text-body text-fg",
              "placeholder:text-subtle focus-visible:outline-2 focus-visible:outline-offset-2",
              error ? "border-risk-high" : "border-line-strong",
            )}
          />
          <Button type="submit" size="lg" disabled={busy || !value.trim()} className="sm:w-auto">
            <Search aria-hidden className="size-5" />
            Tra cứu
          </Button>
        </div>
        {error ? (
          <p id={errorId} role="alert" className="text-body-sm font-medium text-risk-high">
            {error}
          </p>
        ) : null}
        <p id={helpId} className="text-caption text-subtle">
          Tra cứu khớp chính xác với giá trị đã chuẩn hóa trong dữ liệu Blocklist. Không dùng AI và không tự mở đường
          link bạn nhập. Với đường link, hệ thống chỉ so khớp tên miền.
        </p>
      </div>
    </form>
  );
}
