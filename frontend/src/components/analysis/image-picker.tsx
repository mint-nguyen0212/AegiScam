import { ArrowDown, ArrowUp, ImagePlus, Trash2 } from "lucide-react";
import { useEffect, useRef, useState, type ComponentProps, type DragEvent } from "react";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/cn";

import { previewUrl } from "./preview-url";
import type { ImageItem } from "./use-analysis-form";
import { ACCEPTED_IMAGE_TYPES, MAX_IMAGES } from "./validation";

function formatSize(bytes: number): string {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1).replace(".", ",")} MB`;
}

interface ImagePickerProps {
  items: readonly ImageItem[];
  disabled?: boolean;
  onAdd: (files: File[]) => void;
  onRemove: (id: number) => void;
  onMove: (id: number, direction: -1 | 1) => void;
}

/** Vùng tải ảnh (chọn file, kéo thả) và danh sách ảnh có xem trước, sắp xếp lên/xuống, xóa. */
export function ImagePicker({ items, disabled = false, onAdd, onRemove, onMove }: ImagePickerProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const full = items.length >= MAX_IMAGES;
  // Sau khi đổi chỗ, phần tử bị dựng lại ở vị trí mới. Trả focus về đúng nút vừa bấm để dùng bàn phím liên tục.
  const refocus = useRef<{ id: number; direction: -1 | 1 } | null>(null);

  useEffect(() => {
    const target = refocus.current;
    if (!target) return;
    refocus.current = null;
    const index = items.findIndex((item) => item.id === target.id);
    if (index < 0) return;
    const preferred = document.querySelector<HTMLButtonElement>(`[data-move="${target.id}:${target.direction}"]`);
    const other = document.querySelector<HTMLButtonElement>(`[data-move="${target.id}:${-target.direction}"]`);
    (preferred && !preferred.disabled ? preferred : other)?.focus();
  }, [items]);

  const handleDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setDragging(false);
    if (disabled) return;
    onAdd(Array.from(event.dataTransfer.files));
  };

  return (
    <div className="space-y-4">
      <div
        data-testid="image-dropzone"
        onDragOver={(event) => {
          event.preventDefault();
          if (!disabled) setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        className={cn(
          "flex flex-col items-center gap-3 rounded-card border border-dashed px-5 py-8 text-center transition-colors",
          dragging ? "border-brand-pink bg-brand-pink/10" : "border-line-strong bg-white/[0.02]",
        )}
      >
        <ImagePlus aria-hidden className="size-8 text-muted" />
        <div>
          <p className="text-body-sm font-semibold">Kéo ảnh vào đây hoặc dán ảnh từ clipboard</p>
          <p className="mt-1 text-caption text-subtle">
            Tối đa {MAX_IMAGES} ảnh, mỗi ảnh không quá 5 MB. Chấp nhận JPEG, PNG và WebP.
          </p>
        </div>
        <Button variant="secondary" disabled={disabled || full} onClick={() => inputRef.current?.click()}>
          Chọn ảnh
        </Button>
        <input
          ref={inputRef}
          type="file"
          multiple
          hidden
          accept={ACCEPTED_IMAGE_TYPES.join(",")}
          aria-label="Chọn ảnh bằng chứng"
          onChange={(event) => {
            onAdd(Array.from(event.target.files ?? []));
            // Cho phép chọn lại đúng file vừa chọn sau khi xóa.
            event.target.value = "";
          }}
        />
      </div>

      {items.length > 0 ? (
        <ul aria-label="Ảnh đã chọn" className="grid gap-3 sm:grid-cols-2">
          {items.map((item, index) => (
            <li
              key={item.id}
              className="flex items-center gap-3 rounded-control border border-line bg-surface-raised/60 p-2.5"
            >
              <img
                src={previewUrl(item.file)}
                alt={`Xem trước ảnh ${index + 1}`}
                className="size-16 shrink-0 rounded-[0.5rem] border border-line object-cover"
              />
              <div className="min-w-0 flex-1">
                <p className="text-caption font-semibold text-fg">Ảnh {index + 1}</p>
                <p className="truncate text-caption text-subtle" title={item.file.name}>
                  {item.file.name} · {formatSize(item.file.size)}
                </p>
              </div>
              <div className="flex shrink-0 items-center gap-0.5">
                <IconButton
                  label={`Chuyển ảnh ${index + 1} lên trước`}
                  data-move={`${item.id}:-1`}
                  disabled={disabled || index === 0}
                  onClick={() => {
                    refocus.current = { id: item.id, direction: -1 };
                    onMove(item.id, -1);
                  }}
                >
                  <ArrowUp aria-hidden className="size-4" />
                </IconButton>
                <IconButton
                  label={`Chuyển ảnh ${index + 1} xuống sau`}
                  data-move={`${item.id}:1`}
                  disabled={disabled || index === items.length - 1}
                  onClick={() => {
                    refocus.current = { id: item.id, direction: 1 };
                    onMove(item.id, 1);
                  }}
                >
                  <ArrowDown aria-hidden className="size-4" />
                </IconButton>
                <IconButton label={`Xóa ảnh ${index + 1}`} disabled={disabled} onClick={() => onRemove(item.id)}>
                  <Trash2 aria-hidden className="size-4" />
                </IconButton>
              </div>
            </li>
          ))}
        </ul>
      ) : null}
    </div>
  );
}

function IconButton({
  label,
  children,
  ...props
}: { label: string } & Omit<ComponentProps<typeof Button>, "aria-label" | "variant" | "size">) {
  return (
    <Button variant="ghost" aria-label={label} title={label} className="size-9 px-0" {...props}>
      {children}
    </Button>
  );
}
