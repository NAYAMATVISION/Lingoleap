import { expect, test, type APIRequestContext, type Page } from "@playwright/test";

type Solution = { kind: string; texts?: string[]; tokens?: string[]; pairs?: string[][]; text?: string };

async function becomeFreshLearner(page: Page, username = "new_user") {
  await page.request.post("/api/v1/session/bootstrap", { data: { username } });   // the cookie lands in the page's context
  await page.request.post("/api/v1/dev/reset");
}

/** Answers the exercise at the head of the queue (solution from the dev endpoint), then clicks Check. */
async function solve(page: Page, request: APIRequestContext, attemptId: number) {
  const sol: Solution = await (await request.get(`/api/v1/dev/attempts/${attemptId}/next-solution`)).json();
  if (sol.kind === "choice") await page.getByRole("radio", { name: sol.texts![0] }).first().click();
  else if (sol.kind === "fill_blank") await page.getByRole("group", { name: "Choices" }).getByRole("button", { name: sol.texts![0], exact: true }).first().click();
  else if (sol.kind === "translate_bank") {
    for (const t of sol.tokens!) await page.getByLabel("Word bank").getByRole("button", { name: t, exact: true }).first().click();
  } else if (sol.kind === "match_pairs") {
    for (const [a, b] of sol.pairs!) {
      await page.getByRole("button", { name: a, exact: true }).first().click();
      await page.getByRole("button", { name: b, exact: true }).first().click();
    }
  } else await page.getByRole("textbox").fill(sol.text!);   // type_answer, listen_type, speak
  await page.getByRole("button", { name: /^check$/i }).click();
}

/** Gives a wrong answer to the exercise at the head of the queue, then clicks Check (first exercises are choice questions). */
async function wrongAnswer(page: Page, request: APIRequestContext, attemptId: number) {
  const sol: Solution = await (await request.get(`/api/v1/dev/attempts/${attemptId}/next-solution`)).json();
  if (sol.kind === "choice") await page.getByRole("radio").filter({ hasNotText: sol.texts![0] }).first().click();
  else if (sol.kind === "fill_blank") await page.getByRole("group", { name: "Choices" }).getByRole("button").filter({ hasNotText: sol.texts![0] }).first().click();
  else if (sol.kind === "translate_bank") await page.getByLabel("Word bank").getByRole("button").last().click();
  else if (sol.kind === "match_pairs") throw new Error("match_pairs cannot be answered wrongly from here");
  else await page.getByRole("textbox").fill("zzz");
  await page.getByRole("button", { name: /^check$/i }).click();
}

/** From /learn: open the current skill and play its lesson up to the "Lesson Complete!" screen. */
async function playLesson(page: Page) {
  await page.goto("/learn");
  await page.getByRole("button", { name: /ready to start|in progress/i }).first().click();   // the current skill node
  const started = page.waitForResponse((r) => /\/lessons\/\d+\/start$/.test(r.url()) && r.request().method() === "POST");
  await page.getByRole("link", { name: /start \+10 xp/i }).or(page.getByRole("button", { name: /start \+10 xp/i })).click();
  const attemptId = (await (await started).json()).attempt_id as number;
  for (let i = 0; i < 25; i++) {
    const done = page.getByText("Lesson Complete!"), check = page.getByRole("button", { name: /^check$/i });
    await expect(done.or(check)).toBeVisible();              // after the last Continue the app saves, then shows the summary
    if (await done.isVisible()) break;
    await solve(page, page.request, attemptId);
    await page.getByRole("button", { name: /^continue$/i }).click();
  }
  await expect(page.getByText("Lesson Complete!")).toBeVisible();
  await expect(page.getByText(/total xp/i)).toBeVisible();
}

const stats = async (page: Page) => (await page.request.get("/api/v1/me/stats")).json();

test("complete a lesson and see XP", async ({ page }) => {
  await becomeFreshLearner(page);
  await playLesson(page);
  expect((await stats(page)).total_xp).toBeGreaterThan(0);
});

test("time machine: +1 day then a lesson raises the streak", async ({ page }) => {
  await becomeFreshLearner(page);
  await playLesson(page);
  expect((await stats(page)).streak.count).toBe(1);
  await page.goto("/learn");
  await page.getByLabel("Developer tools").first().click();
  await page.getByRole("button", { name: "+1 day" }).click();
  await expect(page.getByTestId("dev-date")).toContainText("+1 days");
  await playLesson(page);
  expect((await stats(page)).streak.count).toBe(2);
});

test("dark mode persists after a reload", async ({ page }) => {
  await becomeFreshLearner(page);
  await page.goto("/settings");
  await page.locator("select[aria-label=Theme]").selectOption("dark");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
});

test("lose the last heart: out-of-hearts screen, and the server blocks a new start", async ({ page }) => {
  await page.request.post("/api/v1/session/bootstrap", { data: { username: "arjun" } });
  await page.request.post("/api/v1/dev/reset");                     // back to the seeded state: 1 heart
  expect((await stats(page)).hearts).toBe(1);
  await page.goto("/learn");
  await page.getByRole("button", { name: /ready to start|in progress/i }).first().click();
  const started = page.waitForResponse((r) => /\/lessons\/\d+\/start$/.test(r.url()) && r.request().method() === "POST");
  await page.getByRole("link", { name: /start \+10 xp/i }).or(page.getByRole("button", { name: /start \+10 xp/i })).click();
  const res = await started;
  const attemptId = (await res.json()).attempt_id as number;
  const lessonId = Number(res.url().match(/lessons\/(\d+)\/start/)![1]);
  await expect(page.getByRole("button", { name: /^check$/i })).toBeVisible();
  await wrongAnswer(page, page.request, attemptId);
  await page.getByRole("button", { name: /^continue$/i }).click();
  await expect(page.getByText("You ran out of hearts")).toBeVisible();
  expect((await stats(page)).hearts).toBe(0);
  const blocked = await page.request.post(`/api/v1/lessons/${lessonId}/start`);
  expect(blocked.status()).toBe(409);
  expect((await blocked.json()).error.code).toBe("OUT_OF_HEARTS");
});

test("shop shows streak repair as unavailable when the streak is safe, profile shows the weekly chart", async ({ page }) => {
  await becomeFreshLearner(page, "maya");
  await page.goto("/shop");
  const row = page.getByRole("listitem").filter({ hasText: "Streak repair" });
  await expect(row).toBeVisible();
  await expect(row.getByRole("button")).toBeDisabled();
  await page.goto("/profile/maya");
  await expect(page.getByRole("img", { name: /XP per day, last 7 days/ })).toBeVisible();
});

test("create an account, log out, reject a wrong password, log back in", async ({ page }) => {
  const user = `e2e_${Date.now().toString(36)}`;
  await page.context().clearCookies();
  await page.goto("/register");
  await page.getByLabel("Display name").fill("E2E Tester");
  await page.getByLabel("Username").fill(user);
  await page.getByLabel("Email").fill(`${user}@example.com`);
  await page.getByLabel("Password").fill("short");
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.locator("form [role=alert]")).toContainText("at least 8");          // server-side rule shown in the form
  await page.getByLabel("Password").fill("a long enough pass");
  await page.getByRole("button", { name: "Create account" }).click();
  await page.waitForURL("**/learn");
  expect((await (await page.request.get("/api/v1/me")).json()).username).toBe(user);

  await page.goto("/settings");
  await expect(page.getByText(`@${user}`)).toBeVisible();
  await page.getByRole("button", { name: "Log out" }).click();
  await page.waitForURL("**/login");

  await page.getByLabel("Username or email").fill(`${user}@example.com`);   // log in with the email
  await page.getByLabel("Password").fill("not the password");
  await page.getByRole("button", { name: "Log in" }).click();
  await expect(page.locator("form [role=alert]")).toHaveText("Wrong username or password");

  await page.getByLabel("Password").fill("a long enough pass");
  await page.getByRole("button", { name: "Log in" }).click();
  await page.waitForURL("**/learn");
  expect((await (await page.request.get("/api/v1/me")).json()).username).toBe(user);
});

test("edit profile, forgot-password page, restart progress, delete account", async ({ page }) => {
  const user = `e2f_${Date.now().toString(36)}`;
  await page.context().clearCookies();
  await page.goto("/register");
  await page.getByLabel("Username").fill(user);
  await page.getByLabel("Email").fill(`${user}@example.com`);
  await page.getByLabel("Password").fill("a long enough pass");
  await page.getByRole("button", { name: "Create account" }).click();
  await page.waitForURL("**/learn");

  await page.goto("/settings");
  const profile = page.getByRole("form", { name: "Profile" });
  await profile.getByLabel("Display name").fill("Renamed Learner");
  await profile.getByLabel("Country").selectOption("IN");
  await profile.getByRole("button", { name: "Save profile" }).click();
  await expect(page.getByText("Profile saved")).toBeVisible();
  const me = await (await page.request.get("/api/v1/me")).json();
  expect(me.display_name).toBe("Renamed Learner");
  expect(me.country).toBe("IN");

  const danger = page.getByRole("group", { name: "Danger zone" });
  await danger.getByLabel("Password to confirm").fill("a long enough pass");
  page.on("dialog", (d) => d.accept());
  await danger.getByRole("button", { name: "Restart my progress" }).click();
  await page.waitForURL("**/learn");

  await page.goto("/settings");
  const zone = page.getByRole("group", { name: "Danger zone" });
  await zone.getByLabel("Password to confirm").fill("a long enough pass");
  await expect(zone.getByRole("button", { name: "Delete my account" })).toBeDisabled();
  await zone.getByLabel("Type DELETE to delete your account").fill("DELETE");
  await zone.getByRole("button", { name: "Delete my account" }).click();
  await page.waitForURL("**/register");
  expect((await page.request.post("/api/v1/auth/login", { data: { username: user, password: "a long enough pass" } })).status()).toBe(401);

  await page.goto("/forgot");
  await page.getByLabel("Email").fill("nobody@example.com");
  await page.getByRole("button", { name: "Send reset link" }).click();
  await expect(page.getByText("Check your inbox.")).toBeVisible();   // same answer whether or not the account exists
});

test("login screen offers the shared demo account, which is locked but usable", async ({ page }) => {
  await page.context().clearCookies();
  await page.goto("/login");
  const notice = page.getByRole("complementary", { name: "Demo information" });
  await expect(notice).toContainText("erased whenever it restarts");     // the free-server warning
  await expect(notice).toContainText("demo1234");
  await notice.getByRole("button", { name: "Use the demo account" }).click();
  await page.waitForURL("**/learn");
  expect((await (await page.request.get("/api/v1/me")).json()).username).toBe("demo");
  await page.goto("/settings");
  await expect(page.getByRole("note")).toContainText("shared demo account");
  await expect(page.getByRole("form", { name: "Profile" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Delete my account" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Restart my progress" })).toBeVisible();
  expect((await page.request.delete("/api/v1/me", { data: { password: "demo1234" } })).status()).toBe(403);
});
