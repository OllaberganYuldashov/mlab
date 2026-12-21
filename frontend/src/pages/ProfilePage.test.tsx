import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";
import type { Me, Profile } from "../api";
import ChatPanel from "../chat/ChatPanel";
import type { ChatMessage } from "../chat/chat";
import messages from "../i18n/uz.json";
import { safeNext } from "../nav";
import SiteHeader from "../SiteHeader";
import { mockApi } from "../test-utils";
import ProfilePage from "./ProfilePage";

const STUDENT: Me = {
  hemis_id: "300000000001",
  full_name: "Aliyev Vali",
  role: "student",
  direction: 2,
  must_change_password: false,
  photo_url: null,
};

const PROFILE: Profile = {
  bio: "ML bo'yicha 3-kurs talabasi",
  email: "vali@example.com",
  phone: "+998901234567",
  photo_url: null,
};

const DIRECTIONS = [
  { id: 1, name: "Dasturiy injiniring" },
  { id: 2, name: "Sun'iy intellekt" },
];

beforeEach(() => {
  document.cookie = "csrftoken=tok-profile";
  vi.stubGlobal("WebSocket", undefined);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
  document.cookie = "csrftoken=; expires=Thu, 01 Jan 1970 00:00:00 GMT";
});

describe("AUTH-09 (#366): Profil sahifasi va avatar", () => {
  it("profil va asosiy ma'lumotlarni yuklaydi, bio/email/phone ni saqlaydi", async () => {
    const calls = mockApi({
      "GET /api/me/profile": () => ({ status: 200, body: PROFILE }),
      "GET /api/directions": () => ({ status: 200, body: DIRECTIONS }),
      "PATCH /api/me/profile": (c) => ({
        status: 200,
        body: {
          ...(c.body as Partial<Profile>),
          phone: "+998911112233",
          photo_url: null,
        },
      }),
    });
    const onProfileUpdated = vi.fn();
    render(<ProfilePage me={STUDENT} onProfileUpdated={onProfileUpdated} />);

    expect(await screen.findByDisplayValue(PROFILE.bio ?? "")).toBeInTheDocument();
    expect(screen.getByText("Aliyev Vali")).toBeInTheDocument();
    expect(screen.getByText("300000000001")).toBeInTheDocument();
    expect(screen.getByText(messages["role.student"])).toBeInTheDocument();
    expect(screen.getByText("Sun'iy intellekt")).toBeInTheDocument();

    const user = userEvent.setup();
    const bioInput = screen.getByLabelText(messages["profile.bio"]);
    const emailInput = screen.getByLabelText(messages["profile.email"]);
    const phoneInput = screen.getByLabelText(messages["profile.phone"]);

    await user.clear(bioInput);
    await user.type(bioInput, "Yangi bio");
    await user.clear(emailInput);
    await user.type(emailInput, "new@example.com");
    await user.clear(phoneInput);
    await user.type(phoneInput, "+998 91 111 22 33");

    await user.click(screen.getByRole("button", { name: messages["profile.save"] }));

    expect(await screen.findByRole("status")).toHaveTextContent(messages["profile.saved"]);
    const patch = calls.find((c) => c.method === "PATCH" && c.path === "/api/me/profile");
    expect(patch?.csrf).toBe("tok-profile");
    expect(patch?.body).toEqual({
      bio: "Yangi bio",
      email: "new@example.com",
      phone: "+998 91 111 22 33",
    });
    // Server normallashtirgan telefon qiymati aks etadi
    expect(phoneInput).toHaveValue("+998911112233");
  });

  it("maydon xatolari (400), tezlik cheklovi (429) va qayta urinishni ko'rsatadi", async () => {
    let profileFail = true;
    let patchReply: { status: number; body?: unknown } = {
      status: 400,
      body: {
        email: ["To'g'ri elektron pochta kiriting."],
        phone: ["Telefon +998 XX XXX XX XX formatida bo'lishi kerak."],
      },
    };
    mockApi({
      "GET /api/me/profile": () =>
        profileFail ? { status: 500, body: {} } : { status: 200, body: PROFILE },
      "GET /api/directions": () => ({ status: 200, body: DIRECTIONS }),
      "PATCH /api/me/profile": () => patchReply,
    });
    render(<ProfilePage me={STUDENT} onProfileUpdated={vi.fn()} />);

    expect(await screen.findByRole("alert")).toHaveTextContent(messages["profile.loadError"]);
    const user = userEvent.setup();
    profileFail = false;
    await user.click(screen.getByRole("button", { name: messages["common.retry"] }));
    expect(await screen.findByDisplayValue(PROFILE.bio ?? "")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: messages["profile.save"] }));
    expect(await screen.findByText("To'g'ri elektron pochta kiriting.")).toBeInTheDocument();
    expect(
      screen.getByText("Telefon +998 XX XXX XX XX formatida bo'lishi kerak."),
    ).toBeInTheDocument();
    expect(screen.getByLabelText(messages["profile.phone"])).toHaveAttribute(
      "aria-invalid",
      "true",
    );

    patchReply = { status: 429, body: {} };
    await user.click(screen.getByRole("button", { name: messages["profile.save"] }));
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["profile.rateLimit"]);
  });

  it("rasm tanlashda oldindan ko'rish, tekshiruv, yuklash, yuqori panel yangilanishi va o'chirish ishlaydi", async () => {
    const createObjectURL = vi
      .spyOn(URL, "createObjectURL")
      .mockReturnValue("blob:http://localhost/preview-1");
    const revokeObjectURL = vi.spyOn(URL, "revokeObjectURL").mockImplementation(() => {});

    const uploadedUrl = "/api/profile-photos/abcdefghijklmnopqrstuvwxyz123456";
    const calls = mockApi({
      "GET /api/auth/me": () => ({ status: 200, body: STUDENT }),
      "GET /api/me/profile": () => ({ status: 200, body: PROFILE }),
      "GET /api/directions": () => ({ status: 200, body: DIRECTIONS }),
      "GET /api/me/announcements": () => ({ status: 200, body: { announcements: [] } }),
      "PUT /api/me/profile/photo": () => ({
        status: 200,
        body: { ...PROFILE, photo_url: uploadedUrl },
      }),
      "DELETE /api/me/profile/photo": () => ({ status: 204 }),
    });

    window.history.replaceState(null, "", "/profile");
    const { container, unmount } = render(<App />);
    expect(await screen.findByDisplayValue(PROFILE.bio ?? "")).toBeInTheDocument();

    const user = userEvent.setup({ applyAccept: false });
    const input = screen.getByLabelText(messages["profile.photoLabel"]) as HTMLInputElement;

    // Noto'g'ri fayl turi rad etiladi
    const badType = new File(["<svg></svg>"], "bad.svg", { type: "image/svg+xml" });
    await user.upload(input, badType);
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["profile.photoTypeError"]);

    // 1 MB dan katta fayl rad etiladi
    const big = new File([new Uint8Array(1024 * 1024 + 1)], "big.png", { type: "image/png" });
    await user.upload(input, big);
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["profile.photoSizeError"]);

    // Yaroqli PNG — oldindan ko'rish darhol chiqadi, bekor qilish tozalaydi
    const png = new File([new Uint8Array([137, 80, 78, 71])], "avatar.png", { type: "image/png" });
    await user.upload(input, png);
    expect(createObjectURL).toHaveBeenCalledTimes(1);
    expect(screen.getByText(messages["profile.photoPreview"])).toBeInTheDocument();
    const previewImg = screen.getByAltText(
      messages["profile.photoAlt"].replace("{name}", STUDENT.full_name),
    );
    expect(previewImg).toHaveAttribute("src", "blob:http://localhost/preview-1");

    await user.click(screen.getByRole("button", { name: messages["profile.photoCancel"] }));
    expect(screen.queryByText(messages["profile.photoPreview"])).toBeNull();
    expect(revokeObjectURL).toHaveBeenCalledWith("blob:http://localhost/preview-1");

    // Qayta tanlab yuklash: PUT /api/me/profile/photo (FormData + CSRF) va yuqori panel darhol yangilanadi
    await user.upload(input, png);
    await user.click(screen.getByRole("button", { name: messages["profile.photoUpload"] }));
    expect(await screen.findByRole("status")).toHaveTextContent(messages["profile.photoSaved"]);

    const putCall = calls.find((c) => c.method === "PUT" && c.path === "/api/me/profile/photo");
    expect(putCall?.csrf).toBe("tok-profile");
    expect(putCall?.body).toBeInstanceOf(FormData);
    expect((putCall?.body as FormData).get("photo")).toBe(png);

    const headerImg = container.querySelector(".header-avatar-btn img");
    expect(headerImg).not.toBeNull();
    expect(headerImg).toHaveAttribute("src", uploadedUrl);

    // Avatarni o'chirish: DELETE /api/me/profile/photo -> yuqori panel bosh harflarga qaytadi
    await user.click(screen.getByRole("button", { name: messages["profile.photoDelete"] }));
    expect(await screen.findByRole("status")).toHaveTextContent(messages["profile.photoDeleted"]);
    const delCall = calls.find((c) => c.method === "DELETE" && c.path === "/api/me/profile/photo");
    expect(delCall?.csrf).toBe("tok-profile");
    expect(container.querySelector(".header-avatar-btn img")).toBeNull();
    expect(container.querySelector(".header-avatar-btn")).toHaveTextContent("AV");

    unmount();
  });

  it("rasm yuklash va o'chirish xatolari (400, 429, 500) hamda tarmoq xatosi to'g'ri ko'rsatiladi", async () => {
    vi.spyOn(URL, "createObjectURL").mockReturnValue("blob:http://localhost/preview-err");
    vi.spyOn(URL, "revokeObjectURL").mockImplementation(() => {});

    let putReply: { status: number; body?: unknown } = {
      status: 400,
      body: { photo: ["Rasm buzilgan."] },
    };
    let delReply: { status: number; body?: unknown } = { status: 429, body: {} };
    mockApi({
      "GET /api/me/profile": () => ({
        status: 200,
        body: { ...PROFILE, photo_url: "/api/profile-photos/existingtoken12345678901234567890" },
      }),
      "GET /api/directions": () => ({ status: 200, body: DIRECTIONS }),
      "PUT /api/me/profile/photo": () => putReply,
      "DELETE /api/me/profile/photo": () => delReply,
    });
    render(<ProfilePage me={STUDENT} onProfileUpdated={vi.fn()} />);
    expect(await screen.findByDisplayValue(PROFILE.bio ?? "")).toBeInTheDocument();

    const user = userEvent.setup();
    const input = screen.getByLabelText(messages["profile.photoLabel"]) as HTMLInputElement;
    const png = new File([new Uint8Array([137, 80, 78, 71])], "a.png", { type: "image/png" });
    await user.upload(input, png);

    await user.click(screen.getByRole("button", { name: messages["profile.photoUpload"] }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Rasm buzilgan.");

    putReply = { status: 429, body: {} };
    await user.click(screen.getByRole("button", { name: messages["profile.photoUpload"] }));
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["profile.rateLimit"]);

    putReply = { status: 500, body: {} };
    await user.click(screen.getByRole("button", { name: messages["profile.photoUpload"] }));
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["profile.photoFailed"]);

    await user.click(screen.getByRole("button", { name: messages["profile.photoDelete"] }));
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["profile.rateLimit"]);

    delReply = { status: 500, body: {} };
    await user.click(screen.getByRole("button", { name: messages["profile.photoDelete"] }));
    expect(await screen.findByRole("alert")).toHaveTextContent(messages["profile.photoFailed"]);
  });

  it("SiteHeader da avatar rasmi, fallback va /profile havolasi ishlaydi", async () => {
    const withPhoto: Me = {
      ...STUDENT,
      photo_url: "/api/profile-photos/token123456789012345678901234567890",
    };
    mockApi({
      "GET /api/me/announcements": () => ({ status: 200, body: { announcements: [] } }),
    });
    const { container } = render(<SiteHeader me={withPhoto} path="/" />);
    const img = container.querySelector(".header-avatar-btn img");
    expect(img).toHaveAttribute("src", withPhoto.photo_url);

    // Rasm yuklanmasa bosh harflarga qaytadi
    if (img) fireEvent.error(img);
    expect(container.querySelector(".header-avatar-btn img")).toBeNull();
    expect(container.querySelector(".header-avatar-btn")).toHaveTextContent("AV");

    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: messages["header.userMenu"] }));
    const menu = screen.getByRole("menu", { name: messages["header.userMenu"] });
    expect(within(menu).getByRole("menuitem", { name: messages["header.profile"] })).toHaveAttribute(
      "href",
      "/profile",
    );
  });

  it("ChatPanel da muallif avatari rasm bo'lsa <img>, yo'q bo'lsa bosh harflar bilan ko'rinadi", async () => {
    const photoUrl = "/api/profile-photos/chattoken1234567890123456789012345";
    const chatMessages: ChatMessage[] = [
      {
        id: 2,
        text: "Rasm bor",
        author: { id: 1, full_name: "Aliyev Vali", role: "student", photo_url: photoUrl },
        created_at: "2026-12-05T05:00:00Z",
        deleted: false,
        scope: "section",
        topic: null,
        recipient_ids: [],
        image_url: null,
      },
      {
        id: 1,
        text: "Rasm yo'q",
        author: { id: 9, full_name: "Karimova Dilnoza", role: "instructor", photo_url: null },
        created_at: "2026-12-05T04:00:00Z",
        deleted: false,
        scope: "section",
        topic: null,
        recipient_ids: [],
        image_url: null,
      },
    ];
    mockApi({
      "GET /api/me/chat": () => ({
        status: 200,
        body: { messages: chatMessages, next_before: null, chat_enabled: true },
      }),
    });
    render(<ChatPanel url="/api/me/chat" socketPath="/ws/student" socket={() => null} />);

    const log = await screen.findByRole("list", { name: messages["chat.log"] });
    const items = within(log).getAllByRole("listitem");
    expect(items).toHaveLength(2);
    // 1-xabar: Karimova Dilnoza (photo_url: null -> KD bosh harflari)
    expect(items[0]?.querySelector("img")).toBeNull();
    expect(items[0]?.querySelector(".avatar-circle")).toHaveTextContent("KD");
    // 2-xabar: Aliyev Vali (photo_url bor -> <img>)
    const chatImg = items[1]?.querySelector("img");
    expect(chatImg).not.toBeNull();
    expect(chatImg).toHaveAttribute("src", photoUrl);
  });

  it("kirmagan foydalanuvchi /profile ga kirsa /login?next=/profile ga yo'naltiriladi va safeNext ruxsat beradi", async () => {
    expect(safeNext("/profile")).toBe("/profile");
    expect(safeNext("/profile/evil")).toBeNull();

    mockApi({
      "GET /api/auth/me": () => ({ status: 403, body: {} }),
    });
    window.history.replaceState(null, "", "/profile");
    render(<App />);

    await waitFor(() => expect(window.location.pathname).toBe("/login"));
    expect(new URLSearchParams(window.location.search).get("next")).toBe("/profile");
  });

  it("o'zbekcha fayl tanlash tugmasi (label.btn) yashirin input bilan bog'langan va fayl nomini ko'rsatadi (#587 D-13)", async () => {
    vi.spyOn(URL, "createObjectURL").mockReturnValue("blob:http://localhost/preview-uz");
    vi.spyOn(URL, "revokeObjectURL").mockImplementation(() => {});
    mockApi({
      "GET /api/me/profile": () => ({ status: 200, body: PROFILE }),
      "GET /api/directions": () => ({ status: 200, body: DIRECTIONS }),
    });

    const { container } = render(<ProfilePage me={STUDENT} onProfileUpdated={vi.fn()} />);
    expect(await screen.findByDisplayValue(PROFILE.bio ?? "")).toBeInTheDocument();

    const photoSection = screen.getByRole("region", { name: messages["profile.photoTitle"] });
    const input = within(photoSection).getByLabelText(
      messages["profile.photoLabel"],
    ) as HTMLInputElement;
    expect(input.type).toBe("file");
    expect(input).toHaveClass("sr-only");

    const label = container.querySelector(
      `label[for="${input.id}"]`,
    ) as HTMLLabelElement | null;
    expect(label).not.toBeNull();
    if (!label) throw new Error("Fayl tanlash label topilmadi");
    expect(label).toHaveClass("btn");
    expect(label.textContent).toBe(messages["profile.photoLabel"]);
    expect(label.control).toBe(input);

    // Fayl tanlanmagan holatda o'zbekcha matn ko'rinadi
    expect(within(photoSection).getByText(messages["file.noneSelected"])).toBeInTheDocument();

    // Label bosilganda bog'langan input'ga click hodisasi boradi
    const onInputClick = vi.fn();
    input.addEventListener("click", onInputClick);
    const user = userEvent.setup();
    await user.click(label);
    expect(onInputClick).toHaveBeenCalledTimes(1);

    // Fayl tanlanganda uning nomi ko'rinadi, bekor qilinganda dastlabki matnga qaytadi
    const png = new File([new Uint8Array([137, 80, 78, 71])], "talaba-rasm.png", {
      type: "image/png",
    });
    await user.upload(input, png);
    expect(within(photoSection).getByText("talaba-rasm.png")).toBeInTheDocument();
    expect(within(photoSection).queryByText(messages["file.noneSelected"])).toBeNull();

    await user.click(within(photoSection).getByRole("button", { name: messages["profile.photoCancel"] }));
    expect(within(photoSection).queryByText("talaba-rasm.png")).toBeNull();
    expect(within(photoSection).getByText(messages["file.noneSelected"])).toBeInTheDocument();
  });
});
