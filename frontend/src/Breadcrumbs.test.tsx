import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it } from "vitest";
import App from "./App";
import Breadcrumbs from "./Breadcrumbs";
import messages from "./i18n/uz.json";
import { mockApi } from "./test-utils";

afterEach(cleanup);

const STUDENT = {
  hemis_id: "123456789012",
  full_name: "Test Talaba",
  role: "student",
  direction: 1,
  must_change_password: false,
};

describe("Breadcrumbs va sahifa navigatsiyasi (UI-07, #347)", () => {
  it("sahifa yo'lini havolalar va aria-current='page' bilan ko'rsatadi", () => {
    render(
      <Breadcrumbs
        items={[
          { label: messages["nav.home"], to: "/" },
          { label: messages["nav.topics"], to: "/topics" },
          { label: "M04", to: "/topics/M04" },
          { label: messages["nav.lab"] },
        ]}
      />,
    );

    const nav = screen.getByRole("navigation", { name: messages["nav.breadcrumbs"] });
    expect(nav).toBeInTheDocument();
    expect(screen.getByRole("link", { name: messages["nav.home"] })).toHaveAttribute("href", "/");
    expect(screen.getByRole("link", { name: messages["nav.topics"] })).toHaveAttribute(
      "href",
      "/topics",
    );
    expect(screen.getByRole("link", { name: "M04" })).toHaveAttribute("href", "/topics/M04");
    expect(screen.getByText(messages["nav.lab"])).toHaveAttribute("aria-current", "page");
  });

  it("ma'ruza oxirgi qadamida Laboratoriya va Mavzu testi havolalarini ko'rsatadi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/course/topics/M04/lecture": () => ({
        status: 200,
        body: {
          topic: { code: "M04", title: "Regressiya" },
          title: "Regressiya",
          prev: "M03",
          next: "M05",
          steps: [
            { order: 1, title: "1-qadam", body: "Kirish.", question: null },
            { order: 2, title: "2-qadam", body: "Xulosa.", question: null },
          ],
        },
      }),
    });
    window.history.replaceState(null, "", "/topics/M04");
    render(<App />);
    const user = userEvent.setup();

    expect(await screen.findByRole("heading", { name: "M04. Regressiya" })).toBeInTheDocument();
    expect(
      screen.getByRole("navigation", { name: messages["nav.breadcrumbs"] }),
    ).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: messages["lecture.goLab"] })).toBeNull();

    await user.click(screen.getByRole("button", { name: messages["lecture.next"] }));
    expect(await screen.findByRole("heading", { name: "2-qadam" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: messages["lecture.goLab"] })).toHaveAttribute(
      "href",
      "/labs/M04",
    );
    expect(screen.getByRole("link", { name: messages["topics.quiz"] })).toHaveAttribute(
      "href",
      "/topics/M04/quiz",
    );
  });

  it("404 sahifasi EmptyState orqali Ma'ruzalarga qaytish havolasini beradi (NFR-12, #588)", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
    });
    window.history.replaceState(null, "", "/mavjud-emas");
    render(<App />);

    expect(await screen.findByRole("heading", { name: messages["notFound.title"] })).toBeInTheDocument();
    expect(screen.getByText(messages["notFound.hint"])).toBeInTheDocument();
    expect(screen.getByRole("link", { name: messages["notFound.backToTopics"] })).toHaveAttribute(
      "href",
      "/topics",
    );
    expect(screen.queryByRole("button", { name: messages["common.retry"] })).toBeNull();
  });
});
