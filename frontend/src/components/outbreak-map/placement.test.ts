import { placeCard, type CardPlacement } from "./placement";

const container = { width: 700, height: 760 };
const card = { width: 288, height: 300 };

function fits(placement: CardPlacement, margin = 8) {
  expect(placement.left).toBeGreaterThanOrEqual(margin);
  expect(placement.top).toBeGreaterThanOrEqual(margin);
  expect(placement.left + card.width).toBeLessThanOrEqual(container.width - margin);
  expect(placement.top + card.height).toBeLessThanOrEqual(container.height - margin);
}

describe("định vị thẻ nổi", () => {
  it("ưu tiên bên phải điểm neo khi đủ chỗ, đường nối chạm cạnh trái của thẻ", () => {
    const placement = placeCard({ anchor: [150, 380], container, card });
    expect(placement.side).toBe("right");
    expect(placement.left).toBeGreaterThan(150);
    expect(placement.line.from).toEqual([150, 380]);
    expect(placement.line.to[0]).toBe(placement.left);
    fits(placement);
  });

  it("hết chỗ bên phải thì lật sang trái, đường nối chạm cạnh phải của thẻ", () => {
    const placement = placeCard({ anchor: [640, 380], container, card });
    expect(placement.side).toBe("left");
    expect(placement.left + card.width).toBeLessThan(640);
    expect(placement.line.to[0]).toBe(placement.left + card.width);
    fits(placement);
  });

  it("điểm neo sát mép trên hoặc dưới thì thẻ được kẹp lại, không bị cắt", () => {
    for (const y of [4, 756]) {
      for (const x of [20, 680]) {
        fits(placeCard({ anchor: [x, y], container, card }));
      }
    }
  });

  it("đường nối luôn kết thúc trên cạnh thẻ, trong khoảng chiều cao của thẻ", () => {
    const placement = placeCard({ anchor: [150, 5], container, card });
    expect(placement.line.to[1]).toBeGreaterThanOrEqual(placement.top);
    expect(placement.line.to[1]).toBeLessThanOrEqual(placement.top + card.height);
  });

  it("khung hẹp không đủ chỗ hai bên thì đặt dưới (hoặc trên khi hết chỗ dưới)", () => {
    const narrow = { width: 320, height: 760 };
    const below = placeCard({ anchor: [160, 100], container: narrow, card });
    expect(below.side).toBe("below");
    expect(below.top).toBeGreaterThan(100);
    expect(below.line.to[1]).toBe(below.top);
    const above = placeCard({ anchor: [160, 700], container: narrow, card });
    expect(above.side).toBe("above");
    expect(above.top + card.height).toBeLessThan(700);
    expect(above.line.to[1]).toBe(above.top + card.height);
    for (const placement of [below, above]) {
      expect(placement.left).toBeGreaterThanOrEqual(8);
      expect(placement.left + card.width).toBeLessThanOrEqual(narrow.width - 8);
    }
  });

  it("khung nhỏ hơn thẻ thì ưu tiên sát lề trên/trái, không ném lỗi", () => {
    const tiny = { width: 200, height: 200 };
    const placement = placeCard({ anchor: [100, 100], container: tiny, card });
    expect(placement.left).toBeGreaterThanOrEqual(8);
    expect(placement.top).toBeGreaterThanOrEqual(8);
  });
});
