import { cn } from "@/lib/cn";

export type ButtonVariant = "primary" | "secondary" | "ghost";
export type ButtonSize = "md" | "lg";

const base =
  "inline-flex shrink-0 items-center justify-center gap-2 rounded-control font-semibold whitespace-nowrap " +
  "transition-colors duration-150 disabled:pointer-events-none disabled:opacity-50 " +
  "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-pink";

const variants: Record<ButtonVariant, string> = {
  // Chữ đen trên nền hồng: chữ trắng không đạt tương phản AA (xem src/design/tokens.test.ts).
  primary: "bg-brand-pink text-brand-black hover:bg-[#ff4a8d] shadow-glow",
  secondary: "border border-line-strong bg-white/[0.03] text-fg hover:bg-white/[0.08]",
  ghost: "text-muted hover:bg-white/[0.06] hover:text-fg",
};

const sizes: Record<ButtonSize, string> = {
  md: "h-10 px-4 text-body-sm",
  lg: "h-12 px-6 text-body",
};

export function buttonClasses(variant: ButtonVariant = "primary", size: ButtonSize = "md", className?: string) {
  return cn(base, variants[variant], sizes[size], className);
}
