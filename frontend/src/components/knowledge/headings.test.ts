import { extractHeadings, slugifyHeading } from "./headings";

describe("slugifyHeading", () => {
  it("bỏ dấu tiếng Việt, đổi đ thành d và nối bằng dấu gạch ngang", () => {
    expect(slugifyHeading("Dấu hiệu nhận biết")).toBe("dau-hieu-nhan-biet");
    expect(slugifyHeading("Đã chuyển tiền? Làm gì!")).toBe("da-chuyen-tien-lam-gi");
    expect(slugifyHeading("  Checklist (3 bước)  ")).toBe("checklist-3-buoc");
  });

  it("chuỗi không còn ký tự chữ số thì trả rỗng", () => {
    expect(slugifyHeading("???")).toBe("");
  });
});

describe("extractHeadings", () => {
  it("lấy tiêu đề cấp 2 và 3 kèm số dòng, id có tiền tố muc-", () => {
    const md = ["## Dấu hiệu nhận biết", "", "Nội dung", "", "### Chi tiết", "", "## Cách xác minh"].join("\n");
    expect(extractHeadings(md)).toEqual([
      { id: "muc-dau-hieu-nhan-biet", text: "Dấu hiệu nhận biết", level: 2, line: 1 },
      { id: "muc-chi-tiet", text: "Chi tiết", level: 3, line: 5 },
      { id: "muc-cach-xac-minh", text: "Cách xác minh", level: 2, line: 7 },
    ]);
  });

  it("hạ tiêu đề cấp 1 xuống cấp 2 và bỏ qua cấp 4 trở xuống", () => {
    const result = extractHeadings("# Một\n\n#### Bốn\n\n##### Năm");
    expect(result.map((item) => [item.text, item.level])).toEqual([["Một", 2]]);
  });

  it("bỏ ký hiệu Markdown nội dòng khỏi chữ hiển thị", () => {
    const [heading] = extractHeadings("## Xem **kỹ** [Tra cứu](/tra-cuu) và `mã` ##");
    expect(heading?.text).toBe("Xem kỹ Tra cứu và mã");
  });

  it("tiêu đề trùng được thêm hậu tố để id không trùng", () => {
    const ids = extractHeadings("## Lưu ý\n\n## Lưu ý\n\n## Lưu ý").map((item) => item.id);
    expect(ids).toEqual(["muc-luu-y", "muc-luu-y-2", "muc-luu-y-3"]);
  });

  it("không nhận dòng # trong khối code và dòng thụt lề như code", () => {
    const md = ["```", "## Trong code", "```", "", "    ## Thụt lề 4 ô", "", "## Thật"].join("\n");
    expect(extractHeadings(md).map((item) => item.text)).toEqual(["Thật"]);
  });

  it("không nhận # không có khoảng trắng và tiêu đề rỗng", () => {
    expect(extractHeadings("#khong-phai\n\n## \n\n##")).toEqual([]);
  });

  it("tiêu đề chỉ có ký hiệu vẫn có id theo thứ tự", () => {
    expect(extractHeadings("## ???")[0]?.id).toBe("muc-1");
  });

  it("chịu được xuống dòng CRLF", () => {
    expect(extractHeadings("## A\r\n\r\n## B").map((item) => item.line)).toEqual([1, 3]);
  });
});
