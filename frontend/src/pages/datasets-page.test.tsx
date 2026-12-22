import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import messages from "../i18n/uz.json";
import { mockApi } from "../test-utils";

const STUDENT = { hemis_id: "123456789012", full_name: "Test Talaba", role: "student", direction: 1, must_change_password: false };

beforeEach(() => vi.stubGlobal("WebSocket", undefined));
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("datasetlar (DAT-02, #353)", () => {
  it("rasm sxemasi, ustun izohlari, 5 qatorlik head() jadvali, manba va litsenziya", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/datasets": () => ({
        status: 200,
        body: [
          {
            name: "iris",
            title: "Iris gullari",
            description: "150 o'lchov",
            source_url: "https://archive.ics.uci.edu/dataset/53/iris",
            license: "CC-BY-4.0",
            license_url: "https://creativecommons.org/licenses/by/4.0/",
            rows: 150,
            columns: ["sepal_length", "sepal_width", "petal_length", "petal_width", "species"],
            size: 3858,
          },
          {
            name: "digits",
            title: "Qo'lda yozilgan raqamlar (8×8)",
            description: "1797 ta tasvir",
            source_url: "https://archive.ics.uci.edu/dataset/80/optical+recognition+of+handwritten+digits",
            license: "CC-BY-4.0",
            license_url: "https://creativecommons.org/licenses/by/4.0/",
            rows: 1797,
            columns: ["p0", "digit"],
            size: 264964,
          },
        ],
      }),
    });
    window.history.replaceState(null, "", "/datasets");
    render(<App />);
    expect(await screen.findByRole("heading", { name: "Iris gullari" })).toBeInTheDocument();
    expect(screen.getByText('df = mlab.load("iris")')).toBeInTheDocument();
    expect(screen.getByText("150 qator, 5 ustun")).toBeInTheDocument();

    // Vizual sxema rasmi va alt matni
    const irisImg = screen.getByRole("img", { name: messages["datasets.alt.iris"] });
    expect(irisImg).toHaveAttribute("src", "/datasets/iris.png");
    expect(screen.getByRole("img", { name: messages["datasets.alt.digits"] })).toHaveAttribute(
      "src",
      "/datasets/digits.png",
    );

    // O'zbekcha ustun izohi va 5 qatorlik head() jadvali (gorizontal scroll konteynerida, #591)
    expect(screen.getByText("Kosachabarg uzunligi (sm)")).toBeInTheDocument();
    const table = screen.getByRole("table", { name: `Iris gullari — ${messages["datasets.previewTitle"]}` });
    expect(within(table).getAllByRole("row")).toHaveLength(6); // 1 sarlavha + 5 qator
    const tableWrap = table.closest(".scroll-x.compact-table-wrap");
    expect(tableWrap).not.toBeNull();
    expect(tableWrap).toHaveAttribute("tabindex", "0");

    const sourceLink = screen.getByRole("link", {
      name: "https://archive.ics.uci.edu/dataset/80/optical+recognition+of+handwritten+digits",
    });
    expect(sourceLink.closest(".dataset-meta-link")).not.toBeNull();

    expect(screen.getAllByRole("link", { name: "CC-BY-4.0" })[0]).toHaveAttribute(
      "href",
      "https://creativecommons.org/licenses/by/4.0/",
    );
    expect(screen.getByRole("link", { name: "https://archive.ics.uci.edu/dataset/53/iris" })).toHaveAttribute(
      "rel",
      "noopener noreferrer",
    );
    const labLinks = screen.getAllByRole("link", { name: messages["datasets.openInLab"] });
    expect(labLinks[0]).toHaveAttribute("href", "/datasets/iris/lab");
    expect(labLinks[1]).toHaveAttribute("href", "/datasets/digits/lab");
  });

  it("o'qituvchida erkin laboratoriya tugmasi ko'rinmaydi", async () => {
    mockApi({
      "GET /api/auth/me": () => ({
        status: 200,
        body: { ...STUDENT, role: "instructor" },
      }),
      "GET /api/datasets": () => ({
        status: 200,
        body: [
          {
            name: "iris",
            title: "Iris gullari",
            description: "150 o'lchov",
            source_url: "https://archive.ics.uci.edu/dataset/53/iris",
            license: "CC-BY-4.0",
            license_url: "https://creativecommons.org/licenses/by/4.0/",
            rows: 150,
            columns: ["sepal_length"],
            size: 3858,
          },
        ],
      }),
    });
    window.history.replaceState(null, "", "/datasets");
    render(<App />);
    expect(await screen.findByRole("heading", { name: "Iris gullari" })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: messages["datasets.openInLab"] })).toBeNull();
  });

  it("bo'sh va ruxsatsiz", async () => {
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/datasets": () => ({ status: 200, body: [] }),
    });
    window.history.replaceState(null, "", "/datasets");
    render(<App />);
    expect(await screen.findByText(messages["datasets.empty"])).toBeInTheDocument();
    cleanup();
    mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/datasets": () => ({ status: 403, body: {} }),
    });
    render(<App />);
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["topics.noAccess"]);
  });
});
