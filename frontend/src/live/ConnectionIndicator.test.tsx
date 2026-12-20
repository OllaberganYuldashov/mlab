/** #582 (MON-10, J1): ulanish indikatori — matn va belgi bilan (faqat rang emas). */
import { act, cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import messages from "../i18n/uz.json";
import { resetStudentSocket } from "../ws/studentSocket";
import ConnectionIndicator, { StudentConnection } from "./ConnectionIndicator";

afterEach(() => {
  cleanup();
  resetStudentSocket();
});

describe("ConnectionIndicator (#582)", () => {
  it.each([
    ["live", messages["conn.live"], "●"],
    ["reconnecting", messages["conn.reconnecting"], "◐"],
    ["offline", messages["conn.offline"], "○"],
  ] as const)("%s — belgi va matn", (state, text, icon) => {
    render(<ConnectionIndicator state={state} />);
    const status = screen.getByRole("status");
    expect(status).toHaveTextContent(text);
    expect(status).toHaveTextContent(icon);
    expect(status).toHaveClass(`conn-${state}`);
  });

  it("qo'shimcha izoh ko'rsatiladi", () => {
    render(
      <ConnectionIndicator state="reconnecting" detail="har 5 soniyada" />,
    );
    expect(screen.getByRole("status")).toHaveTextContent("har 5 soniyada");
  });

  it("talaba: WS yo'q — qayta ulanmoqda; brauzer oflayn — uzilgan", () => {
    render(<StudentConnection />);
    expect(screen.getByRole("status")).toHaveClass("conn-reconnecting");
    act(() => {
      Object.defineProperty(navigator, "onLine", {
        value: false,
        configurable: true,
      });
      window.dispatchEvent(new Event("offline"));
    });
    expect(screen.getByRole("status")).toHaveClass("conn-offline");
    act(() => {
      Object.defineProperty(navigator, "onLine", {
        value: true,
        configurable: true,
      });
      window.dispatchEvent(new Event("online"));
    });
    expect(screen.getByRole("status")).toHaveClass("conn-reconnecting");
  });
});
