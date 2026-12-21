/** COM-04 (#368): matn va rasm (fayl yoki Ctrl+V screenshot) yuborish formasi. */
import { type ClipboardEvent, type FormEvent, useEffect, useId, useMemo, useRef, useState } from "react";
import { t } from "../i18n";
import {
  ALLOWED_IMAGE_TYPES,
  MAX_IMAGE_BYTES,
  TEXT_MAX,
  extractPastedImage,
} from "./chat";

export default function ChatComposer({
  label,
  busy,
  onSend,
}: {
  label: string;
  busy: boolean;
  onSend: (payload: { text: string; image: File | null }) => Promise<boolean>;
}) {
  const [text, setText] = useState("");
  const [image, setImage] = useState<File | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const inputId = useId();
  const fileInputId = useId();

  const previewUrl = useMemo(() => (image ? URL.createObjectURL(image) : null), [image]);

  useEffect(() => {
    if (!previewUrl) return;
    return () => URL.revokeObjectURL(previewUrl);
  }, [previewUrl]);

  function pickFile(file: File | null) {
    setFileError(null);
    if (!file) return;
    if (!ALLOWED_IMAGE_TYPES.has(file.type)) {
      setFileError(t("chat.imageBadType"));
      return;
    }
    if (file.size > MAX_IMAGE_BYTES) {
      setFileError(t("chat.imageTooLarge"));
      return;
    }
    setImage(file);
  }

  function handlePaste(event: ClipboardEvent<HTMLTextAreaElement>) {
    const pasted = extractPastedImage(event.clipboardData);
    if (pasted) {
      event.preventDefault();
      pickFile(pasted);
    }
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (busy || (!text.trim() && !image)) return;
    setFileError(null);
    const ok = await onSend({ text, image });
    if (ok) {
      setText("");
      setImage(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  }

  return (
    <form className="chat-form" onSubmit={(e) => void handleSubmit(e)}>
      <div className="chat-composer-input">
        <label htmlFor={inputId}>
          {label}
          <textarea
            id={inputId}
            value={text}
            maxLength={TEXT_MAX}
            rows={2}
            onChange={(e) => setText(e.target.value)}
            onPaste={handlePaste}
          />
        </label>
        <div className="chat-composer-bar">
          <div className="file-picker">
            <input
              ref={fileInputRef}
              id={fileInputId}
              type="file"
              accept="image/png,image/jpeg,image/webp"
              className="sr-only file-picker-input"
              disabled={busy}
              onChange={(e) => pickFile(e.target.files?.[0] ?? null)}
            />
            <label
              htmlFor={fileInputId}
              className="btn btn-secondary btn-sm file-picker-btn"
            >
              {t("chat.attachImage")}
            </label>
            <span className="file-picker-name">
              {image ? image.name || t("chat.imagePreviewAlt") : t("file.noneSelected")}
            </span>
          </div>
          <span className="muted chat-paste-hint">{t("chat.pasteHint")}</span>
        </div>
        {previewUrl && (
          <div className="chat-preview">
            <img src={previewUrl} alt={t("chat.imagePreviewAlt")} className="chat-preview-img" />
            <button
              type="button"
              className="btn-secondary btn-sm"
              disabled={busy}
              onClick={() => {
                setImage(null);
                if (fileInputRef.current) fileInputRef.current.value = "";
              }}
            >
              {t("chat.removeImage")}
            </button>
          </div>
        )}
        {fileError && (
          <p role="alert" className="field-error">
            {fileError}
          </p>
        )}
      </div>
      <button
        type="submit"
        className="btn-primary"
        disabled={busy || (!text.trim() && !image)}
      >
        {t("chat.send")}
      </button>
    </form>
  );
}
