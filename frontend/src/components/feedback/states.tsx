import { Hammer, Inbox, LoaderCircle, OctagonExclamationPoint, RotateCcw } from "lucide-react";
import { Component, type ReactNode } from "react";

import { Button, ButtonLink } from "@/components/ui/button";
import { cn } from "@/lib/cn";

interface StateProps {
  title: string;
  description?: ReactNode;
  action?: ReactNode;
  className?: string;
}

function StateShell({ icon, title, description, action, className, role }: StateProps & { icon: ReactNode; role?: string }) {
  return (
    <div
      role={role}
      className={cn(
        "flex flex-col items-center gap-4 rounded-card border border-line bg-surface/60 px-6 py-12 text-center",
        className,
      )}
    >
      <div className="grid size-12 place-items-center rounded-full border border-line-strong bg-white/[0.04]">
        {icon}
      </div>
      <div className="max-w-md">
        <h2 className="text-card font-semibold">{title}</h2>
        {description ? <div className="mt-2 text-body-sm text-muted">{description}</div> : null}
      </div>
      {action ? <div className="flex flex-wrap justify-center gap-3">{action}</div> : null}
    </div>
  );
}

export function LoadingState({ title = "Đang tải…", description, className }: Partial<StateProps>) {
  return (
    <StateShell
      role="status"
      className={className}
      title={title}
      description={description}
      icon={<LoaderCircle aria-hidden className="size-6 animate-spin text-brand-pink" />}
    />
  );
}

export function EmptyState(props: StateProps) {
  return <StateShell {...props} icon={<Inbox aria-hidden className="size-6 text-muted" />} />;
}

interface ErrorStateProps extends Partial<StateProps> {
  onRetry?: () => void;
}

export function ErrorState({ title = "Đã có lỗi xảy ra", description, onRetry, action, className }: ErrorStateProps) {
  return (
    <StateShell
      role="alert"
      className={className}
      title={title}
      description={description}
      icon={<OctagonExclamationPoint aria-hidden className="size-6 text-risk-high" />}
      action={
        action ??
        (onRetry ? (
          <Button variant="secondary" onClick={onRetry}>
            <RotateCcw aria-hidden className="size-4" />
            Thử lại
          </Button>
        ) : undefined)
      }
    />
  );
}

/**
 * Trạng thái cho route chưa làm xong. Chỉ hiện ở route đó, không có nút dẫn tới tính năng chưa có
 * (T-07 mục 3).
 */
export function ComingSoonState({ feature, task }: { feature: string; task: string }) {
  return (
    <StateShell
      title="Đang phát triển"
      description={
        <>
          Màn hình {feature} đang được xây dựng ({task}). Hiện chưa có dữ liệu để hiển thị.
        </>
      }
      icon={<Hammer aria-hidden className="size-6 text-muted" />}
      action={
        <ButtonLink to="/tong-quan" variant="secondary">
          Về Tổng quan
        </ButtonLink>
      }
    />
  );
}

interface ErrorBoundaryProps {
  children: ReactNode;
  fallback?: ReactNode;
}

interface ErrorBoundaryState {
  hasError: boolean;
}

/** Bắt lỗi render. Không ghi nội dung người dùng vào console, chỉ ghi loại lỗi. */
export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  state: ErrorBoundaryState = { hasError: false };

  static getDerivedStateFromError(): ErrorBoundaryState {
    return { hasError: true };
  }

  componentDidCatch(error: Error) {
    console.error("render_error", error.name);
  }

  render() {
    if (this.state.hasError) {
      return (
        this.props.fallback ?? (
          <ErrorState
            title="Trang gặp lỗi khi hiển thị"
            description="Bạn có thể tải lại trang. Nếu lỗi lặp lại, hãy quay về Tổng quan."
            onRetry={() => window.location.reload()}
          />
        )
      );
    }
    return this.props.children;
  }
}
