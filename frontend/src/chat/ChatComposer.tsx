/**
 * COM-04 (#368), COM-07 (#606): matn va rasm (fayl, Ctrl+V screenshot yoki sudrab tashlash) yuborish
 * formasi. Ixcham blok: textarea + 📎 + Yuborish; Enter — yuborish, Shift+Enter — yangi qator.
 */
import {
  type ClipboardEvent,
  type DragEvent,
  type FormEvent,
  type KeyboardEvent,
  useEffect,
  useId,
  useMemo,
  useRef,
  useState,
} from "react";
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
  const [dragging, setDragging] = useState(false);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const inputId = useId();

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

  function hasFiles(event: DragEvent<HTMLFormElement>): boolean {
    return Array.from(event.dataTransfer?.types ?? []).includes("Files");
  }

  function handleDragOver(event: DragEvent<HTMLFormElement>) {
    if (!hasFiles(event)) return;
    event.preventDefault();
    setDragging(true);
  }

  function handleDragLeave(event: DragEvent<HTMLFormElement>) {
    const next = event.relatedTarget;
    if (next instanceof Node && event.currentTarget.contains(next)) return;
    setDragging(false);
  }

  function handleDrop(event: DragEvent<HTMLFormElement>) {
    if (!hasFiles(event)) return;
    event.preventDefault();
    setDragging(false);
    if (busy) return;
    pickFile(event.dataTransfer.files?.[0] ?? null);
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    // IME (masalan, kirill klaviatura tanlovi) tarkibida Enter — tanlovni tasdiqlash, yuborish emas.
    if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing) return;
    event.preventDefault();
    void submit();
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    await submit();
  }

  async function submit() {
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
    <form
      className={`chat-form${dragging ? " chat-drop-active" : ""}`}
      onSubmit={(e) => void handleSubmit(e)}
      onDragEnter={handleDragOver}
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
    >
      <label htmlFor={inputId} className="sr-only">
        {label}
      </label>
      {dragging && (
        <p className="chat-drop-hint" aria-hidden="true">
          {t("chat.dropHint")}
        </p>
      )}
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
      <div className="chat-composer-row">
        <textarea
          id={inputId}
          value={text}
          maxLength={TEXT_MAX}
          rows={1}
          placeholder={t("chat.placeholder")}
          aria-describedby={`${inputId}-hint`}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={handleKeyDown}
          onPaste={handlePaste}
        />
        <input
          ref={fileInputRef}
          type="file"
          accept="image/png,image/jpeg,image/webp"
          className="sr-only"
          tabIndex={-1}
          aria-label={t("chat.attachImage")}
          onChange={(e) => pickFile(e.target.files?.[0] ?? null)}
        />
        <button
          type="button"
          className="btn-secondary chat-attach-btn"
          aria-label={t("chat.attachButton")}
          title={t("chat.attachButton")}
          disabled={busy}
          onClick={() => fileInputRef.current?.click()}
        >
          <span aria-hidden="true">📎</span>
        </button>
        <button
          type="submit"
          className="btn-primary"
          disabled={busy || (!text.trim() && !image)}
        >
          {t("chat.send")}
        </button>
      </div>
      <p id={`${inputId}-hint`} className="muted chat-paste-hint">
        {t("chat.pasteHint")}
      </p>
      {fileError && (
        <p role="alert" className="field-error">
          {fileError}
        </p>
      )}
    </form>
  );
}
