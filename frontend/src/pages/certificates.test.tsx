import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import messages from "../i18n/uz.json";
import { mockApi } from "../test-utils";
import { resetStudentSocket } from "../ws/studentSocket";
import MyCertificates, { type CertificateOut } from "./MyCertificates";
import VerifyCertificatePage, { type CertificateVerifyOut } from "./VerifyCertificatePage";

const TOKEN = "AbCdEfGhIjKlMnOpQrStUvWxYz012345";

const VALID: CertificateVerifyOut = {
  status: "valid",
  number: "MLAB-2026-0001",
  full_name: "Aliyev Vali",
  course: "Machine Learning",
  instructor: "Karimova Dilnoza",
  issued_at: "2026-12-08T05:00:00Z",
  revoked_at: null,
};

const CERTS: CertificateOut[] = [
  {
    number: "MLAB-2026-0001",
    course: "Machine Learning",
    score: "92.00",
    issued_at: "2026-12-08T05:00:00Z",
    revoked: false,
    pdf_url: "/api/me/certificates/MLAB-2026-0001.pdf",
    verify_url: `http://localhost:3000/verify/${TOKEN}`,
  },
  {
    number: "MLAB-2026-0002",
    course: "Machine Learning (eski)",
    score: "90.00",
    issued_at: "2026-11-01T05:00:00Z",
    revoked: true,
    pdf_url: "/api/me/certificates/MLAB-2026-0002.pdf",
    verify_url: `http://localhost:3000/verify/${TOKEN}x`,
  },
];

beforeEach(() => {
  resetStudentSocket();
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.history.pushState({}, "", "/");
});

describe("GRD-06 (#308): ochiq sertifikat tekshirish sahifasi", () => {
  it("haqiqiy sertifikat: holat va ma'lumotlar, Hemis ID va ball yo'q", async () => {
    const calls = mockApi({
      [`GET /api/certificates/verify/${TOKEN}`]: () => ({ status: 200, body: VALID }),
    });
    render(<VerifyCertificatePage token={TOKEN} />);
    const status = await screen.findByText(messages["cert.verify.valid"]);
    expect(status).toHaveAttribute("data-status", "valid");
    expect(screen.getByText("Aliyev Vali")).toBeInTheDocument();
    expect(screen.getByText("Karimova Dilnoza")).toBeInTheDocument();
    expect(screen.getByText("MLAB-2026-0001")).toBeInTheDocument();
    expect(screen.getByText("08.12.2026 10:00")).toBeInTheDocument();
    expect(calls).toHaveLength(1);
  });

  it("bekor qilingan sertifikat: ogohlantirish va bekor qilingan vaqt", async () => {
    mockApi({
      [`GET /api/certificates/verify/${TOKEN}`]: () => ({
        status: 200,
        body: { ...VALID, status: "revoked", revoked_at: "2026-12-09T07:30:00Z" },
      }),
    });
    render(<VerifyCertificatePage token={TOKEN} />);
    const status = await screen.findByText(
      messages["cert.verify.revoked"].replace("{time}", "09.12.2026 12:30"),
    );
    expect(status).toHaveAttribute("data-status", "revoked");
    expect(status).toHaveClass("alert-error");
  });

  it("topilmadi (404), 429 va server xatosi alohida xabar va ErrorState harakati bilan", async () => {
    mockApi({});
    render(<VerifyCertificatePage token={TOKEN} />);
    const notFoundAlert = await screen.findByRole("alert");
    expect(notFoundAlert).toHaveTextContent(messages["cert.verify.notFound"]);
    expect(within(notFoundAlert).getByRole("link", { name: messages["notFound.back"] })).toHaveAttribute(
      "href",
      "/",
    );
    cleanup();

    mockApi({ [`GET /api/certificates/verify/${TOKEN}`]: () => ({ status: 429, body: {} }) });
    render(<VerifyCertificatePage token={TOKEN} />);
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["cert.verify.tooMany"]);
    expect(screen.getByRole("button", { name: messages["common.retry"] })).toBeInTheDocument();
    cleanup();

    let attempt = 0;
    mockApi({
      [`GET /api/certificates/verify/${TOKEN}`]: () => {
        attempt += 1;
        return attempt === 1 ? { status: 500, body: {} } : { status: 200, body: VALID };
      },
    });
    render(<VerifyCertificatePage token={TOKEN} />);
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["cert.verify.error"]);
    await userEvent.setup().click(screen.getByRole("button", { name: messages["common.retry"] }));
    expect(await screen.findByText(messages["cert.verify.valid"])).toBeInTheDocument();
  });

  it("noto'g'ri shakldagi kalit serverga yuborilmaydi", async () => {
    const calls = mockApi({});
    render(<VerifyCertificatePage token="short" />);
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["cert.verify.notFound"]);
    expect(calls).toHaveLength(0);
  });

  it("App: /verify/<token> kirmagan mehmonga ham ochiladi", async () => {
    window.history.pushState({}, "", `/verify/${TOKEN}`);
    mockApi({
      "GET /api/auth/me": () => ({ status: 401, body: {} }),
      [`GET /api/certificates/verify/${TOKEN}`]: () => ({ status: 200, body: VALID }),
    });
    render(<App />);
    expect(
      await screen.findByRole("heading", { name: messages["cert.verify.title"] }),
    ).toBeInTheDocument();
    expect(await screen.findByText(messages["cert.verify.valid"])).toBeInTheDocument();
  });
});

describe("GRD-05, GRD-07 (#308): talabaning sertifikatlari", () => {
  it("amaldagisi uchun PDF va tekshirish havolasi, bekor qilinganida faqat belgi", async () => {
    mockApi({ "GET /api/me/certificates": () => ({ status: 200, body: CERTS }) });
    render(<MyCertificates />);
    const items = await screen.findAllByRole("listitem");
    expect(items).toHaveLength(2);

    const [active, revoked] = items as [HTMLElement, HTMLElement];
    expect(within(active).getByText(messages["cert.status.valid"])).toBeInTheDocument();
    const pdf = within(active).getByRole("link", { name: messages["cert.mine.download"] });
    expect(pdf).toHaveAttribute("href", "/api/me/certificates/MLAB-2026-0001.pdf");
    expect(pdf).toHaveAttribute("download");
    expect(
      within(active).getByRole("link", { name: messages["cert.mine.verify"] }),
    ).toHaveAttribute("href", `/verify/${TOKEN}`);

    expect(within(revoked).getByText(messages["cert.status.revoked"])).toBeInTheDocument();
    expect(within(revoked).queryByRole("link")).not.toBeInTheDocument();
    expect(within(revoked).getByText(messages["cert.mine.revokedHint"])).toBeInTheDocument();
  });

  it("sertifikat yo'q, xato yoki kutilmagan javob — bo'lim ko'rinmaydi", async () => {
    for (const response of [
      { status: 200, body: [] },
      { status: 403, body: {} },
      { status: 200, body: {} },
    ]) {
      const calls = mockApi({ "GET /api/me/certificates": () => response });
      const { container } = render(<MyCertificates />);
      await vi.waitFor(() => expect(calls).toHaveLength(1));
      expect(container).toBeEmptyDOMElement();
      cleanup();
    }
  });

  it("tashqi yoki noto'g'ri havolalar ko'rsatilmaydi", async () => {
    mockApi({
      "GET /api/me/certificates": () => ({
        status: 200,
        body: [
          {
            ...CERTS[0],
            pdf_url: "https://evil.example/x.pdf",
            verify_url: `https://evil.example/verify/${TOKEN}`,
          },
        ],
      }),
    });
    render(<MyCertificates />);
    const item = await screen.findByRole("listitem");
    expect(within(item).queryByRole("link")).not.toBeInTheDocument();
  });
});
