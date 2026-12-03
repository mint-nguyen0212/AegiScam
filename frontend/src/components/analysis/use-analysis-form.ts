import { useCallback, useRef, useState } from "react";

import type { AnalysisDraft } from "./draft-context";
import { releasePreviewUrl } from "./preview-url";
import { screenImages } from "./validation";

export interface ImageItem {
  id: number;
  file: File;
}

let nextId = 1;
const toItem = (file: File): ImageItem => ({ id: nextId++, file });

/** State của form nhập: văn bản, danh sách ảnh có thứ tự, thông báo lỗi khi thêm ảnh. */
export function useAnalysisForm(initial?: AnalysisDraft | null) {
  const [text, setText] = useState(initial?.text ?? "");
  const [items, setItemsState] = useState<ImageItem[]>(() => (initial?.images ?? []).map(toItem));
  const [messages, setMessages] = useState<string[]>([]);
  const [announcement, setAnnouncement] = useState("");
  // `addFiles` chạy bất đồng bộ (đọc magic bytes), nên cần giá trị mới nhất để tính chỗ còn lại.
  const itemsRef = useRef(items);

  const commit = useCallback((next: ImageItem[]) => {
    itemsRef.current = next;
    setItemsState(next);
  }, []);

  const addFiles = useCallback(
    async (incoming: readonly File[]) => {
      if (incoming.length === 0) return;
      const { accepted, messages: rejected } = await screenImages(incoming, itemsRef.current.length);
      setMessages(rejected);
      if (accepted.length > 0) {
        commit([...itemsRef.current, ...accepted.map(toItem)]);
        setAnnouncement(`Đã thêm ${accepted.length} ảnh.`);
      }
    },
    [commit],
  );

  const remove = useCallback(
    (id: number) => {
      const index = itemsRef.current.findIndex((item) => item.id === id);
      const target = itemsRef.current[index];
      if (!target) return;
      releasePreviewUrl(target.file);
      commit(itemsRef.current.filter((item) => item.id !== id));
      setAnnouncement(`Đã xóa ảnh ${index + 1}.`);
    },
    [commit],
  );

  const move = useCallback(
    (id: number, direction: -1 | 1) => {
      const list = [...itemsRef.current];
      const from = list.findIndex((item) => item.id === id);
      const to = from + direction;
      const a = list[from];
      const b = list[to];
      if (!a || !b) return;
      list[from] = b;
      list[to] = a;
      commit(list);
      setAnnouncement(`Đã chuyển ảnh ${from + 1} sang vị trí ${to + 1}.`);
    },
    [commit],
  );

  const dismissMessages = useCallback(() => setMessages([]), []);

  return { text, setText, items, messages, announcement, addFiles, remove, move, dismissMessages };
}
