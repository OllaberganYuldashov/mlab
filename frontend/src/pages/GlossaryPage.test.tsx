import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it } from "vitest";
import messages from "../i18n/uz.json";
import { mockApi } from "../test-utils";
import GlossaryPage from "./GlossaryPage";

afterEach(cleanup);

const TERMS = [
  {
    slug: "accuracy",
    term: "Accuracy",
    definition: "To'g'ri bashoratlar ulushi.",
    example: "100 dan 90 tasi to'g'ri.",
    topics: ["M11"],
  },
  {
    slug: "overfitting",
    term: "Overfitting",
    definition: "Model shovqinni yodlab olishi.",
    example: "",
    topics: ["M05"],
  },
];

describe("CNT-02 (#357): GlossaryPage", () => {
  it("atamalarni alifbo bo'yicha ko'rsatadi va qidiruv ishlaydi", async () => {
    mockApi({
      "GET /api/course/glossary": () => ({ status: 200, body: { terms: TERMS } }),
    });
    const user = userEvent.setup();
    render(<GlossaryPage />);

    expect(await screen.findByText("Accuracy")).toBeInTheDocument();
    expect(screen.getByText("Overfitting")).toBeInTheDocument();

    const sectionA = screen.getByRole("region", { name: "A" });
    expect(within(sectionA).getByText("Accuracy")).toBeInTheDocument();
    expect(within(sectionA).getByRole("link", { name: "M11" })).toHaveAttribute("href", "/topics/M11");

    const search = screen.getByRole("searchbox", { name: messages["glossary.searchLabel"] });
    await user.type(search, "shovqin");
    expect(screen.queryByText("Accuracy")).toBeNull();
    expect(screen.getByText("Overfitting")).toBeInTheDocument();

    await user.clear(search);
    await user.type(search, "mavjud-emas-xyz");
    expect(screen.getByText(messages["glossary.noResults"])).toBeInTheDocument();
  });

  it("xato bo'lganda qayta urinish tugmasini ko'rsatadi", async () => {
    let calls = 0;
    mockApi({
      "GET /api/course/glossary": () => {
        calls += 1;
        return calls === 1 ? { status: 500, body: {} } : { status: 200, body: { terms: [] } };
      },
    });
    const user = userEvent.setup();
    render(<GlossaryPage />);

    expect(await screen.findByRole("alert")).toHaveTextContent(messages["glossary.loadError"]);
    await user.click(screen.getByRole("button", { name: messages["common.retry"] }));
    expect(await screen.findByText(messages["glossary.empty"])).toBeInTheDocument();
  });
});
