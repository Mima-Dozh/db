// Run with Playwright and Chromium installed; see README.md.
const assert = require("node:assert/strict");
const { chromium } = require("playwright");

(async () => {
  const base = process.env.BASE_URL || "http://127.0.0.1:8000";
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM_PATH,
    args: ["--no-sandbox"],
  });
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on("pageerror", (error) => errors.push(error.message));
    let signedIn = false;
    let logoutFails = false;
    let registrations = 0;
    const identity = {
      user: { user_id: 1, name: "Тест", email: "test@example.org" },
      csrf_token: "test-csrf",
    };
    const organizations = Array.from({ length: 21 }, (_, index) => ({
      organization_id: index + 1,
      name: `Организация ${index + 1}`,
      contact_email: null,
    }));
    const events = [];
    await page.route("**/*", async (route) => {
      const request = route.request();
      const url = new URL(request.url());
      const pathname = url.pathname;
      if (
        !pathname.startsWith("/auth/") &&
        !["/organizations", "/conferences"].includes(pathname)
      )
        return route.continue();
      const respond = (status, data) =>
        route.fulfill({
          status,
          contentType: "application/json",
          body: status === 204 ? "" : JSON.stringify(data),
        });
      if (pathname === "/auth/me")
        return respond(
          signedIn ? 200 : 401,
          signedIn ? identity : { detail: "Войдите в аккаунт" },
        );
      if (["/auth/login", "/auth/register"].includes(pathname)) {
        assert.equal(request.headers()["x-requested-with"], "conference-app");
        if (pathname === "/auth/register") registrations += 1;
        signedIn = true;
        return respond(200, identity);
      }
      if (!signedIn) return respond(401, { detail: "Войдите в аккаунт" });
      if (request.method() === "POST")
        assert.equal(request.headers()["x-csrf-token"], "test-csrf");
      if (pathname === "/auth/logout") {
        if (logoutFails) return respond(503, { detail: "Повторите позже" });
        signedIn = false;
        return respond(204);
      }
      const rows = pathname === "/organizations" ? organizations : events;
      if (request.method() === "POST") {
        const record = request.postDataJSON();
        record[
          pathname === "/organizations" ? "organization_id" : "conference_id"
        ] = rows.length + 1;
        rows.unshift(record);
        return respond(201, record);
      }
      const offset = Number(url.searchParams.get("offset"));
      const limit = Number(url.searchParams.get("limit"));
      return respond(200, {
        items: rows.slice(offset, offset + limit),
        total: rows.length,
      });
    });

    await page.goto(`${base}/events`);
    await page.waitForURL("**/login");
    await page.getByRole("link", { name: "Регистрация", exact: true }).click();
    await page.getByLabel("Ваше имя").fill("Тест");
    await page.getByLabel("Email", { exact: true }).fill("test@example.org");
    await page.getByLabel("Пароль", { exact: true }).fill("test-password-123");
    await page.getByLabel("Повторите пароль").fill("different-password");
    await page.getByRole("button", { name: "Зарегистрироваться" }).click();
    assert.equal(
      await page
        .locator("#account-confirm")
        .evaluate((node) => node.validity.valid),
      false,
    );
    assert.equal(registrations, 0);
    await page.getByLabel("Повторите пароль").fill("test-password-123");
    await page.getByRole("button", { name: "Зарегистрироваться" }).click();
    await page.waitForURL("**/events");
    await page.locator("#workspace").waitFor({ state: "visible" });

    await page.getByRole("link", { name: "Организации", exact: true }).click();
    await page.locator("#organization-list li").first().waitFor();
    assert.equal(await page.locator("#organization-list li").count(), 20);
    await page.getByRole("button", { name: "Показать ещё" }).click();
    await page.waitForFunction(
      () => document.querySelectorAll("#organization-list li").length === 21,
    );
    await page.getByLabel("Название организации").fill("Новый организатор");
    await page.getByRole("button", { name: "Создать организацию" }).click();
    await page
      .locator("#organization-list h3", { hasText: "Новый организатор" })
      .waitFor();

    await page.getByRole("link", { name: "Мероприятия", exact: true }).click();
    await page.getByLabel("Название мероприятия").fill("Новая конференция");
    await page.getByLabel("Дата начала").fill("2029-03-10");
    await page.getByLabel("Дата окончания").fill("2029-03-09");
    await page.getByRole("button", { name: "Создать мероприятие" }).click();
    assert.equal(events.length, 0);
    await page.getByLabel("Дата окончания").fill("2029-03-11");
    await page
      .getByLabel("Организация-организатор")
      .selectOption({ label: "Новый организатор" });
    await page.getByRole("button", { name: "Создать мероприятие" }).click();
    await page
      .locator("#event-list h3", { hasText: "Новая конференция" })
      .waitFor();
    assert.equal(events[0].organization_id, 22);
    await page
      .locator("#event-list .organizer-name", { hasText: "Новый организатор" })
      .waitFor();

    await page.setViewportSize({ width: 375, height: 812 });
    assert.equal(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= window.innerWidth,
      ),
      true,
    );
    logoutFails = true;
    await page.getByRole("button", { name: "Выйти", exact: true }).click();
    await page.getByRole("button", { name: "Повторить выход" }).waitFor();
    assert.equal(await page.locator("#workspace").isVisible(), true);
    logoutFails = false;
    await page.getByRole("button", { name: "Повторить выход" }).click();
    await page.waitForURL("**/login");
    await page.getByLabel("Email", { exact: true }).fill("test@example.org");
    await page.getByLabel("Пароль", { exact: true }).fill("test-password-123");
    await page.getByRole("button", { name: "Войти", exact: true }).click();
    await page.waitForURL("**/events");
    await page.locator("#workspace").waitFor({ state: "visible" });
    signedIn = false;
    await page.locator("#refresh-button").click();
    await page.waitForURL("**/login");
    assert.deepEqual(errors, []);
    console.log(
      "Browser smoke passed: guest redirect, registration, login, organization pagination/creation, event creation, date validation, logout failure/retry, expired session, mobile width; no JS errors.",
    );
  } finally {
    await browser.close();
  }
})()
  .catch((error) => {
    console.error(error);
    process.exitCode = 1;
  });
