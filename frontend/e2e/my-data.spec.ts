import { expect, test } from "@playwright/test";
import messages from "../src/i18n/uz.json" with { type: "json" };

/** RPT-05 (I5-15, #314; #599): talaba o'z ma'lumotlarini aynan 5 bo'limda ko'radi; JSON eksport yo'q. */
const SAMPLE_DATA = {
  profile: {
    account: {
      hemis_id: "300000000001",
      full_name: "Karimov Jasur",
      role: "student",
      direction: "Sun'iy intellekt",
      date_joined: "2026-09-01T05:00:00Z",
      last_login: "2026-12-08T07:30:00Z",
    },
    contacts: {
      bio: "ML talaba",
      email: "jasur@example.uz",
      phone: "+998901234567",
      photo_url: null,
    },
    consents: {
      total: 1,
      items: [{ policy_version: "2026-09-01", accepted_at: "2026-09-01T05:01:00Z" }],
    },
  },
  membership: {
    total: 1,
    items: [
      {
        section: "AI-21",
        course: "Machine Learning",
        status: "approved",
        requested_at: "2026-09-02T06:00:00Z",
        decided_at: "2026-09-02T07:00:00Z",
      },
    ],
  },
  scores: {
    score: {
      total: "84.50",
      recommended: "84.50",
      max: 100,
      components: [
        { key: "practical", weight: 40, percent: "90.00", points: "36.00", available: true },
        { key: "independent", weight: 30, percent: "80.00", points: "24.00", available: true },
        { key: "knowledge", weight: 20, percent: "85.00", points: "17.00", available: true },
        { key: "activity", weight: 10, percent: "75.00", points: "7.50", available: true },
      ],
      confirmed: null,
    },
    final_grades: { total: 0, items: [] },
    quizzes: {
      total: 1,
      items: [
        {
          topic: "M01",
          number: 1,
          started_at: "2026-10-01T09:00:00Z",
          submitted_at: "2026-10-01T09:12:00Z",
          score: 9,
          max_score: 10,
        },
      ],
    },
    submissions: {
      total: 1,
      items: [
        {
          assignment: "M02",
          title: "Chiziqli regressiya",
          kind: "lab",
          status: "done",
          score: 95,
          final_score: "95.00",
          penalty_percent: 0,
          policy: "on_time",
          understanding: "passed",
          created_at: "2026-10-10T10:00:00Z",
          finished_at: "2026-10-10T10:01:00Z",
        },
      ],
    },
  },
  activity: {
    sessions: {
      total: 1,
      items: [
        {
          id: 1,
          started_at: "2026-12-08T06:00:00Z",
          last_seen_at: "2026-12-08T07:15:00Z",
          ended_at: null,
          online_seconds: 4500,
          ip: "198.51.100.10",
          device: "Desktop",
          browser: "Chrome",
          os: "Linux",
        },
      ],
    },
    events: { total: 4, items: [] },
    lab_events: { total: 1, items: [] },
    active_time: { total: 1, items: [{ day: "2026-12-08", topic: "M02", kind: "lab", seconds: 5400 }] },
  },
  certificates: {
    total: 1,
    items: [
      {
        number: "MLAB-2026-ABCD1234",
        course: "Machine Learning",
        score: "95.00",
        issued_at: "2026-12-07T10:05:00Z",
        revoked_at: null,
      },
    ],
  },
};

test("RPT-05: talaba Mening ma'lumotlarim sahifasini 5 bo'limda ko'radi", async ({ page }) => {
  let exportCalls = 0;
  await page.route("**/api/auth/me", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        hemis_id: "300000000001",
        full_name: "Karimov Jasur",
        role: "student",
        direction: 1,
        must_change_password: false,
        photo_url: null,
      }),
    }),
  );
  await page.route("**/api/me/announcements", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ announcements: [] }),
    }),
  );
  await page.route("**/api/me/data/export", (route) => {
    exportCalls += 1;
    return route.fulfill({ status: 404, contentType: "application/json", body: "{}" });
  });
  await page.route("**/api/me/data", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(SAMPLE_DATA),
    }),
  );

  await page.goto("/my-data");
  await expect(page.getByRole("heading", { name: messages["myData.title"] })).toBeVisible();

  const account = page.getByRole("region", { name: messages["myData.section.account"] });
  await expect(account).toContainText("300000000001");
  await expect(account).toContainText("Sun'iy intellekt");
  await expect(account).toContainText("2026-09-01");

  await expect(page.getByRole("main").getByRole("region")).toHaveCount(5);
  await expect(page.getByRole("region", { name: messages["myData.section.memberships"] })).toContainText(
    "AI-21",
  );
  const scores = page.getByRole("region", { name: messages["myData.section.scores"] });
  await expect(scores).toContainText("84.50");
  await expect(scores).toContainText("9 / 10");
  await expect(scores).toContainText("Chiziqli regressiya");
  await expect(page.getByRole("region", { name: messages["myData.section.sessions"] })).toContainText(
    "198.51.100.10",
  );
  const certs = page.getByRole("region", { name: messages["myData.section.certificates"] });
  await expect(certs).toContainText("MLAB-2026-ABCD1234");

  // Chat va AI matni sahifada yo'q; JSON eksport tugmasi ham, so'rovi ham yo'q
  await expect(page.getByRole("button", { name: /JSON/ })).toHaveCount(0);
  expect(exportCalls).toBe(0);

  // Qorong'i rejimda ham bo'limlar aniq ko'rinadi
  await page.getByRole("button", { name: messages["theme.label"] }).click();
  await page.getByRole("menuitemradio", { name: new RegExp(messages["theme.dark"]) }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await expect(account).toBeVisible();
});
