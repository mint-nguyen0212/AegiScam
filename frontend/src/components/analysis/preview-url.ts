/**
 * URL xem trước cho ảnh người dùng chọn. Tạo khi cần và nhớ theo `File`, thu hồi khi ảnh bị xóa.
 * Không thu hồi lúc component unmount bằng effect: StrictMode (dev) mô phỏng unmount rồi mount
 * lại với cùng state, nên làm vậy sẽ để lại URL đã bị thu hồi.
 */
const cache = new WeakMap<File, string>();

export function previewUrl(file: File): string {
  let url = cache.get(file);
  if (!url) {
    url = URL.createObjectURL(file);
    cache.set(file, url);
  }
  return url;
}

export function releasePreviewUrl(file: File): void {
  const url = cache.get(file);
  if (url) {
    URL.revokeObjectURL(url);
    cache.delete(file);
  }
}
