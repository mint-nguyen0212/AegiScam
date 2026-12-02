import {
  detectImageType,
  MAX_IMAGE_BYTES,
  MAX_IMAGES,
  MAX_TEXT_LENGTH,
  screenImages,
  validateDraft,
} from "./validation";
import { fakeFile, JPEG_HEAD, PNG_HEAD, WEBP_HEAD } from "./test-files";

describe("detectImageType (magic bytes)", () => {
  it("nhận ra JPEG, PNG, WebP", () => {
    expect(detectImageType(JPEG_HEAD)).toBe("image/jpeg");
    expect(detectImageType(PNG_HEAD)).toBe("image/png");
    expect(detectImageType(WEBP_HEAD)).toBe("image/webp");
  });

  it("từ chối RIFF không phải WebP, GIF, PDF và dữ liệu quá ngắn", () => {
    const wav = new Uint8Array([0x52, 0x49, 0x46, 0x46, 0, 0, 0, 0, 0x57, 0x41, 0x56, 0x45]);
    const gif = new Uint8Array([0x47, 0x49, 0x46, 0x38, 0x39, 0x61, 0, 0, 0, 0, 0, 0]);
    const pdf = new Uint8Array([0x25, 0x50, 0x44, 0x46, 0x2d, 0x31, 0x2e, 0x34]);
    expect(detectImageType(wav)).toBeNull();
    expect(detectImageType(gif)).toBeNull();
    expect(detectImageType(pdf)).toBeNull();
    expect(detectImageType(new Uint8Array([0xff, 0xd8]))).toBeNull();
    expect(detectImageType(new Uint8Array())).toBeNull();
  });
});

describe("screenImages", () => {
  it("nhận ảnh hợp lệ và giữ nguyên thứ tự", async () => {
    const a = fakeFile("a.jpg", JPEG_HEAD);
    const b = fakeFile("b.png", PNG_HEAD);
    const result = await screenImages([a, b], 0);
    expect(result.accepted).toEqual([a, b]);
    expect(result.messages).toEqual([]);
  });

  it("từ chối ảnh lớn hơn 5 MB và nói rõ tên file", async () => {
    const big = fakeFile("to.jpg", JPEG_HEAD, { size: MAX_IMAGE_BYTES + 1 });
    const result = await screenImages([big], 0);
    expect(result.accepted).toEqual([]);
    expect(result.messages).toEqual(['Ảnh "to.jpg" vượt quá 5 MB.']);
  });

  it("nhận ảnh đúng 5 MB", async () => {
    const edge = fakeFile("vua.jpg", JPEG_HEAD, { size: MAX_IMAGE_BYTES });
    expect((await screenImages([edge], 0)).accepted).toEqual([edge]);
  });

  it("từ chối file đổi đuôi giả mạo dù khai báo MIME là ảnh", async () => {
    const fake = fakeFile("hinh.png", new TextEncoder().encode("MZ day khong phai anh"), { type: "image/png" });
    const result = await screenImages([fake], 0);
    expect(result.accepted).toEqual([]);
    expect(result.messages[0]).toContain("không phải ảnh JPEG, PNG hoặc WebP hợp lệ");
  });

  it("nhận ảnh thật dù MIME rỗng hoặc đuôi sai", async () => {
    const real = fakeFile("khong-duoi", PNG_HEAD, { type: "" });
    expect((await screenImages([real], 0)).accepted).toEqual([real]);
  });

  it("chỉ nhận tới đủ 6 ảnh và báo số ảnh bị bỏ qua", async () => {
    const files = Array.from({ length: 4 }, (_, index) => fakeFile(`${index}.jpg`, JPEG_HEAD));
    const result = await screenImages(files, 4);
    expect(result.accepted).toEqual(files.slice(0, MAX_IMAGES - 4));
    expect(result.messages).toEqual([
      `Chỉ gửi được tối đa ${MAX_IMAGES} ảnh cho mỗi lần phân tích. Đã bỏ qua 2 ảnh vượt giới hạn.`,
    ]);
  });
});

describe("validateDraft", () => {
  it("báo lỗi khi rỗng, kể cả chỉ có khoảng trắng", () => {
    expect(validateDraft({ text: "", imageCount: 0 }).form).toBe("Cần nhập nội dung hoặc tải lên ít nhất một ảnh.");
    expect(validateDraft({ text: "  \n ", imageCount: 0 }).form).toBeDefined();
  });

  it("hợp lệ khi chỉ có văn bản hoặc chỉ có ảnh", () => {
    expect(validateDraft({ text: "xin chào", imageCount: 0 })).toEqual({});
    expect(validateDraft({ text: "", imageCount: 1 })).toEqual({});
  });

  it("báo lỗi khi văn bản vượt 5.000 ký tự, đúng 5.000 thì hợp lệ", () => {
    expect(validateDraft({ text: "a".repeat(MAX_TEXT_LENGTH), imageCount: 0 })).toEqual({});
    expect(validateDraft({ text: "a".repeat(MAX_TEXT_LENGTH + 1), imageCount: 0 }).text).toContain("5.000");
  });

  it("báo lỗi khi quá 6 ảnh", () => {
    expect(validateDraft({ text: "x", imageCount: MAX_IMAGES + 1 }).form).toContain("tối đa 6 ảnh");
  });
});
