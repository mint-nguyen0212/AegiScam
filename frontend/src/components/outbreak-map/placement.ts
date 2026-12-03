/**
 * Định vị thẻ nổi và đường nối (leader line) cạnh một tỉnh (T-13F). Hàm thuần, đơn vị là pixel trong
 * khung chứa bản đồ. Thẻ ưu tiên nằm bên phải điểm neo, hết chỗ thì lật sang trái, hết chỗ nữa thì
 * đặt dưới hoặc trên. Thẻ luôn được kẹp trong khung để không bị cắt.
 */
import type { Point } from "./geometry";

export interface Size {
  width: number;
  height: number;
}

export type CardSide = "right" | "left" | "below" | "above";

export interface CardPlacement {
  left: number;
  top: number;
  side: CardSide;
  /** Đường nối từ điểm neo trên tỉnh tới cạnh gần nhất của thẻ. */
  line: { from: Point; to: Point };
}

export interface PlaceCardInput {
  anchor: Point;
  container: Size;
  card: Size;
  /** Khoảng cách giữa điểm neo và cạnh thẻ (chỗ cho đường nối). */
  gap?: number;
  /** Lề tối thiểu giữa thẻ và mép khung. */
  margin?: number;
}

/** Kẹp `value` vào [min, max]. Khung nhỏ hơn thẻ (max < min) thì ưu tiên `min`, tức sát lề. */
function clamp(value: number, min: number, max: number): number {
  return Math.max(min, Math.min(value, Math.max(min, max)));
}

export function placeCard({ anchor, container, card, gap = 44, margin = 8 }: PlaceCardInput): CardPlacement {
  const [ax, ay] = anchor;
  const spaceRight = container.width - ax - gap - margin;
  const spaceLeft = ax - gap - margin;
  const inset = 14;

  let side: CardSide;
  if (card.width <= spaceRight) side = "right";
  else if (card.width <= spaceLeft) side = "left";
  else {
    const spaceBelow = container.height - ay - gap - margin;
    const spaceAbove = ay - gap - margin;
    if (card.height <= spaceBelow) side = "below";
    else if (card.height <= spaceAbove) side = "above";
    else side = spaceBelow >= spaceAbove ? "below" : "above";
  }

  if (side === "right" || side === "left") {
    const left = side === "right" ? ax + gap : ax - gap - card.width;
    const top = clamp(ay - card.height / 2, margin, container.height - card.height - margin);
    const attachY = clamp(ay, top + inset, top + card.height - inset);
    const attachX = side === "right" ? left : left + card.width;
    return { left, top, side, line: { from: anchor, to: [attachX, attachY] } };
  }

  const left = clamp(ax - card.width / 2, margin, container.width - card.width - margin);
  const top = side === "below" ? ay + gap : ay - gap - card.height;
  const clampedTop = clamp(top, margin, container.height - card.height - margin);
  const attachX = clamp(ax, left + inset, left + card.width - inset);
  const attachY = side === "below" ? clampedTop : clampedTop + card.height;
  return { left, top: clampedTop, side, line: { from: anchor, to: [attachX, attachY] } };
}
