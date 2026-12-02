/** Công cụ dùng chung cho test: tạo `File` có magic bytes đúng loại ảnh mà không cần ảnh thật. */
export const JPEG_HEAD = new Uint8Array([0xff, 0xd8, 0xff, 0xe0, 0x00, 0x10, 0x4a, 0x46, 0x49, 0x46, 0x00, 0x01]);
export const PNG_HEAD = new Uint8Array([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 0x00, 0x00, 0x00, 0x0d]);
export const WEBP_HEAD = new Uint8Array([0x52, 0x49, 0x46, 0x46, 0x24, 0x00, 0x00, 0x00, 0x57, 0x45, 0x42, 0x50]);

interface FakeFileOptions {
  type?: string;
  /** Kích thước mong muốn (byte). Mặc định đúng bằng độ dài `head`. */
  size?: number;
}

export function fakeFile(name: string, head: Uint8Array, options: FakeFileOptions = {}): File {
  const { type = "image/jpeg", size } = options;
  const body = new Uint8Array(Math.max(size ?? head.length, head.length));
  body.set(head);
  return new File([body], name, { type });
}

/** jsdom không có `URL.createObjectURL`. Gọi trong `beforeAll` của test có preview ảnh. */
export function stubObjectUrls(): void {
  let counter = 0;
  URL.createObjectURL = () => `blob:test/${++counter}`;
  URL.revokeObjectURL = () => {};
}
