/**
 * Kiểm tra đầu vào phía client theo D6 (kiro.md). Server vẫn kiểm tra lại, đây chỉ để báo lỗi sớm.
 * Loại ảnh được xác định bằng magic bytes, không tin đuôi file hay `file.type`.
 */
export const MAX_IMAGES = 6;
export const MAX_IMAGE_BYTES = 5 * 1024 * 1024;
export const MAX_TEXT_LENGTH = 5000;
export const ACCEPTED_IMAGE_TYPES = ["image/jpeg", "image/png", "image/webp"] as const;
export type AcceptedImageType = (typeof ACCEPTED_IMAGE_TYPES)[number];

const HEAD_BYTES = 12;

/** Nhận diện JPEG, PNG, WebP từ vài byte đầu. Trả `null` nếu không khớp loại nào. */
export function detectImageType(head: Uint8Array): AcceptedImageType | null {
  const startsWith = (offset: number, bytes: readonly number[]) =>
    head.length >= offset + bytes.length && bytes.every((byte, index) => head[offset + index] === byte);

  if (startsWith(0, [0xff, 0xd8, 0xff])) return "image/jpeg";
  if (startsWith(0, [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a])) return "image/png";
  // WebP: "RIFF" + 4 byte kích thước + "WEBP".
  if (startsWith(0, [0x52, 0x49, 0x46, 0x46]) && startsWith(8, [0x57, 0x45, 0x42, 0x50])) return "image/webp";
  return null;
}

async function readHead(file: Blob): Promise<Uint8Array> {
  const slice = file.slice(0, HEAD_BYTES);
  if (typeof slice.arrayBuffer === "function") return new Uint8Array(await slice.arrayBuffer());
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(new Uint8Array(reader.result as ArrayBuffer));
    reader.onerror = () => reject(reader.error);
    reader.readAsArrayBuffer(slice);
  });
}

export async function sniffImageType(file: Blob): Promise<AcceptedImageType | null> {
  try {
    return detectImageType(await readHead(file));
  } catch {
    return null;
  }
}

function shortName(name: string): string {
  const clean = name.trim() || "ảnh không tên";
  return clean.length > 40 ? `${clean.slice(0, 37)}…` : clean;
}

export interface ScreenResult {
  accepted: File[];
  messages: string[];
}

/**
 * Lọc các file mới thêm. `currentCount` là số ảnh đã chọn trước đó, dùng để tính chỗ còn lại.
 * Thứ tự kiểm tra: kích thước (không cần đọc file), loại ảnh (magic bytes), số lượng.
 */
export async function screenImages(incoming: readonly File[], currentCount: number): Promise<ScreenResult> {
  const accepted: File[] = [];
  const messages: string[] = [];
  let overLimit = 0;

  for (const file of incoming) {
    if (file.size > MAX_IMAGE_BYTES) {
      messages.push(`Ảnh "${shortName(file.name)}" vượt quá 5 MB.`);
      continue;
    }
    if ((await sniffImageType(file)) === null) {
      messages.push(`"${shortName(file.name)}" không phải ảnh JPEG, PNG hoặc WebP hợp lệ.`);
      continue;
    }
    if (currentCount + accepted.length >= MAX_IMAGES) {
      overLimit += 1;
      continue;
    }
    accepted.push(file);
  }

  if (overLimit > 0) {
    messages.push(`Chỉ gửi được tối đa ${MAX_IMAGES} ảnh cho mỗi lần phân tích. Đã bỏ qua ${overLimit} ảnh vượt giới hạn.`);
  }
  return { accepted, messages };
}

export interface DraftErrors {
  text?: string;
  form?: string;
}

export function validateDraft(input: { text: string; imageCount: number }): DraftErrors {
  const errors: DraftErrors = {};
  if (input.text.length > MAX_TEXT_LENGTH) {
    errors.text = `Nội dung dài hơn ${MAX_TEXT_LENGTH.toLocaleString("vi-VN")} ký tự. Hãy rút gọn hoặc tách thành nhiều lần phân tích.`;
  }
  if (input.imageCount > MAX_IMAGES) {
    errors.form = `Chỉ gửi được tối đa ${MAX_IMAGES} ảnh cho mỗi lần phân tích.`;
  }
  if (input.text.trim().length === 0 && input.imageCount === 0) {
    errors.form = "Cần nhập nội dung hoặc tải lên ít nhất một ảnh.";
  }
  return errors;
}
