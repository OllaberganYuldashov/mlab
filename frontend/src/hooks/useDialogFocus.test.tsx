import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useRef, useState } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { useDialogFocus } from "./useDialogFocus";

afterEach(cleanup);

function TestModalHost({
  busy = false,
  empty = false,
  useExplicitTriggerRef = false,
}: {
  busy?: boolean;
  empty?: boolean;
  useExplicitTriggerRef?: boolean;
}) {
  const [open, setOpen] = useState(false);
  const dialogRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement | null>(null);

  useDialogFocus(dialogRef, {
    open,
    onClose: busy ? undefined : () => setOpen(false),
    ...(useExplicitTriggerRef ? { returnFocusTo: triggerRef } : {}),
  });

  return (
    <div>
      <button
        type="button"
        ref={triggerRef}
        onClick={() => setOpen(true)}
      >
        Ochish
      </button>
      <button type="button">Tashqi tugma</button>
      {open && (
        <div ref={dialogRef} role="dialog" aria-modal="true" tabIndex={-1}>
          {empty ? (
            <p>Faqat matn</p>
          ) : (
            <>
              <input aria-label="Qiymat" />
              <button type="button">Saqlash</button>
              <button type="button" onClick={() => setOpen(false)}>
                Yopish
              </button>
            </>
          )}
        </div>
      )}
    </div>
  );
}

describe("useDialogFocus (NFR-13 #586)", () => {
  it("ochilganda fokus ichkariga kiradi, Tab/Shift+Tab siklda qoladi, Escape fokusni qaytaradi", async () => {
    const user = userEvent.setup();
    render(<TestModalHost />);

    const trigger = screen.getByRole("button", { name: "Ochish" });
    await user.click(trigger);

    const input = screen.getByLabelText("Qiymat");
    const saveBtn = screen.getByRole("button", { name: "Saqlash" });
    const closeBtn = screen.getByRole("button", { name: "Yopish" });

    expect(document.activeElement).toBe(input);

    await user.tab();
    expect(document.activeElement).toBe(saveBtn);
    await user.tab();
    expect(document.activeElement).toBe(closeBtn);
    await user.tab();
    expect(document.activeElement).toBe(input);

    await user.tab({ shift: true });
    expect(document.activeElement).toBe(closeBtn);

    // Fokus tashqariga chiqib qolsa ham Tab/Shift+Tab uni dialog ichiga qaytaradi
    const outside = screen.getByRole("button", { name: "Tashqi tugma" });
    outside.focus();
    await user.tab();
    expect(document.activeElement).toBe(input);

    outside.focus();
    await user.tab({ shift: true });
    expect(document.activeElement).toBe(closeBtn);

    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(document.activeElement).toBe(trigger);
  });

  it("onClose berilmaganida (masalan busy) Escape dialogni yopmaydi", async () => {
    const user = userEvent.setup();
    render(<TestModalHost busy />);

    await user.click(screen.getByRole("button", { name: "Ochish" }));
    expect(screen.getByRole("dialog")).toBeInTheDocument();

    await user.keyboard("{Escape}");
    expect(screen.getByRole("dialog")).toBeInTheDocument();
  });

  it("fokuslanuvchi element yo'q bo'lsa dialogning o'zi fokuslanadi va Tab tashqariga chiqmaydi", async () => {
    const user = userEvent.setup();
    render(<TestModalHost empty useExplicitTriggerRef />);

    const trigger = screen.getByRole("button", { name: "Ochish" });
    await user.click(trigger);
    const dialog = screen.getByRole("dialog");
    expect(document.activeElement).toBe(dialog);

    await user.tab();
    expect(document.activeElement).toBe(dialog);

    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(document.activeElement).toBe(trigger);
  });

  it("shartli render (default open=true) unmount bo'lganda fokusni ochgan elementga qaytaradi", async () => {
    const onClose = vi.fn();
    function ConditionalModal({ onDismiss }: { onDismiss: () => void }) {
      const ref = useRef<HTMLDivElement>(null);
      useDialogFocus(ref, { onClose: onDismiss });
      return (
        <div ref={ref} role="dialog" aria-modal="true">
          <button type="button" onClick={onDismiss}>
            Bekor
          </button>
        </div>
      );
    }
    function Host() {
      const [shown, setShown] = useState(false);
      return (
        <div>
          <button type="button" onClick={() => setShown(true)}>
            Modalni ochish
          </button>
          {shown && (
            <ConditionalModal
              onDismiss={() => {
                onClose();
                setShown(false);
              }}
            />
          )}
        </div>
      );
    }

    const user = userEvent.setup();
    render(<Host />);
    const openBtn = screen.getByRole("button", { name: "Modalni ochish" });
    await user.click(openBtn);
    const cancelBtn = screen.getByRole("button", { name: "Bekor" });
    expect(document.activeElement).toBe(cancelBtn);

    await user.click(cancelBtn);
    expect(onClose).toHaveBeenCalledTimes(1);
    expect(document.activeElement).toBe(openBtn);
  });
});
