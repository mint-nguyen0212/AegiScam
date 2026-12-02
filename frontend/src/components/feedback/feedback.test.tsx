import { render, screen } from "@testing-library/react";

import analysisKnown from "@examples/analysis_known_campaign.json";

import { RiskBadge, SampleDataBadge } from "./badges";
import { Disclaimer, DISCLAIMER_TEXT, StubBanner, STUB_TEXT } from "./notices";

describe("StubBanner", () => {
  it("hiển thị khi model_info.is_stub=true (ví dụ contract)", () => {
    expect(analysisKnown.model_info.is_stub).toBe(true);
    render(<StubBanner isStub={analysisKnown.model_info.is_stub} />);
    expect(screen.getByRole("status")).toHaveTextContent(STUB_TEXT);
  });

  it.each([false, null, undefined])("không hiển thị khi is_stub=%s", (value) => {
    const { container } = render(<StubBanner isStub={value} />);
    expect(container).toBeEmptyDOMElement();
  });
});

describe("SampleDataBadge", () => {
  it("hiển thị nhãn Dữ liệu mẫu", () => {
    render(<SampleDataBadge />);
    expect(screen.getByText("Dữ liệu mẫu")).toBeInTheDocument();
  });
});

describe("RiskBadge", () => {
  it.each([
    ["low", "Rủi ro thấp", "bg-risk-low"],
    ["medium", "Cần thận trọng", "bg-risk-medium"],
    ["high", "Rủi ro cao", "bg-risk-high"],
  ] as const)("mức %s có chữ %s, màu riêng và chữ đen", (level, label, color) => {
    render(<RiskBadge level={level} />);
    const badge = screen.getByText(label);
    expect(badge).toHaveClass(color, "text-brand-black");
    expect(badge.querySelector("svg")).not.toBeNull();
  });
});

describe("Disclaimer", () => {
  it("mặc định nêu AI không thay thế xác minh", () => {
    render(<Disclaimer />);
    expect(screen.getByText(DISCLAIMER_TEXT)).toBeInTheDocument();
  });
});
