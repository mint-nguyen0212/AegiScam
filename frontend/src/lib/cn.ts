import { clsx, type ClassValue } from "clsx";
import { extendTailwindMerge } from "tailwind-merge";

/**
 * `tailwind-merge` cần biết thang cỡ chữ tùy biến trong `src/index.css`. Nếu không, nó coi
 * `text-body` là màu chữ và xóa mất khi gộp với `text-fg`.
 */
const twMerge = extendTailwindMerge({
  extend: {
    theme: {
      text: ["caption", "body", "body-sm", "card", "section", "page", "hero"],
    },
  },
});

/** Ghép class Tailwind, class sau ghi đè class trước cùng nhóm. */
export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs));
}
