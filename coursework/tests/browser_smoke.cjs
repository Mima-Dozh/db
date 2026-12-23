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
    let signups = 0;
    let catalogStatus = null;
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
        !["/organizations", "/conferences"].includes(pathname) &&
        !pathname.startsWith("/conferences/") &&
        !pathname.startsWith("/catalog/events")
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
      if (["POST", "PUT"].includes(request.method()))
        assert.equal(request.headers()["x-csrf-token"], "test-csrf");
      if (pathname === "/catalog/events") {
        return respond(200, {items: [{
          ...events[0], organization_name: "Новый организатор",
          available_seats: 75, registration_status: catalogStatus,
        }], total: 1});
      }
      if (pathname === "/catalog/events/1/signup" && request.method() === "POST") {
        signups += 1;
        catalogStatus = "registered";
        return respond(200, {conference_id: 1, status: catalogStatus});
      }
      if (pathname === "/auth/logout") {
        if (logoutFails) return respond(503, { detail: "Повторите позже" });
        signedIn = false;
        return respond(204);
      }
      if (pathname.startsWith("/conferences/") && request.method() === "PUT") {
        const id = Number(pathname.split("/").pop());
        const index = events.findIndex((event) => event.conference_id === id);
        assert.ok(index >= 0);
        events[index] = { ...request.postDataJSON(), conference_id: id };
        return respond(200, events[index]);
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
    await page.getByLabel("Пароль", { exact: true }).fill("test-pass-123");
    await page.getByLabel("Повторите пароль").fill("other-pass-123");
    await page.getByRole("button", { name: "Зарегистрироваться" }).click();
    assert.equal(
      await page
        .locator("#account-confirm")
        .evaluate((node) => node.validity.valid),
      false,
    );
    assert.equal(registrations, 0);
    await page.getByLabel("Повторите пароль").fill("test-pass-123");
    await page.getByRole("button", { name: "Зарегистрироваться" }).click();
    await page.waitForURL("**/events");
    await page.locator("#workspace").waitFor({ state: "visible" });

    await page.getByRole("link", { name: "Организации", exact: true }).click();
    await page.locator("#records tbody tr").first().waitFor();
    assert.equal(await page.locator("#records tbody tr").count(), 20);
    await page.locator("#records-next").click();
    await page.getByText("21–21 из 21", {exact: true}).waitFor();
    assert.equal(await page.locator("#records tbody tr").count(), 1);
    await page.locator("#records-prev").click();
    await page.getByText("1–20 из 21", {exact: true}).waitFor();
    await page.getByLabel("Название", {exact: true}).fill("Новый организатор");
    await page.getByRole("button", {name: "Сохранить", exact: true}).click();
    await page.getByRole("cell", {name: "Новый организатор", exact: true}).waitFor();

    await page.getByRole("link", { name: "Мероприятия", exact: true }).click();
    await page.getByLabel("Название мероприятия").fill("Новая конференция");
    await page.getByLabel("Описание мероприятия").fill("Доклады и обсуждения");
    await page.getByLabel("Место проведения").fill("Москва, зал 1");
    await page.getByLabel("Вместимость").fill("50");
    await page.getByLabel("Дата начала").fill("2029-03-10");
    await page.getByLabel("Время начала", { exact: true }).fill("09:00");
    await page.getByLabel("Время окончания", { exact: true }).fill("18:00");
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

    assert.equal(events[0].start_time, "09:00");
    assert.equal(events[0].capacity, 50);
    await page
      .getByRole("button", { name: "Редактировать", exact: true })
      .click();
    assert.equal(
      await page.getByLabel("Описание мероприятия").inputValue(),
      "Доклады и обсуждения",
    );
    await page
      .getByLabel("Название мероприятия")
      .fill("Обновлённая конференция");
    await page.getByLabel("Вместимость").fill("75");
    await page.getByLabel("Время окончания", { exact: true }).fill("19:00");
    await page.getByRole("button", { name: "Сохранить изменения" }).click();
    await page
      .locator("#event-list h3", { hasText: "Обновлённая конференция" })
      .waitFor();
    assert.equal(events.length, 1);
    assert.equal(events[0].capacity, 75);
    assert.equal(events[0].end_time, "19:00");
    await page
      .getByRole("button", { name: "Редактировать", exact: true })
      .click();
    await page.getByRole("button", { name: "Отменить редактирование" }).click();
    assert.equal(
      await page.getByLabel("Название мероприятия").inputValue(),
      "",
    );
    await page.getByRole("button", { name: "Создать мероприятие" }).waitFor();

    events.push({
      conference_id: 99,
      title: "Старое мероприятие",
      starts_on: "2020-01-01",
      ends_on: "2020-01-01",
      start_time: null,
      end_time: null,
      description: null,
      venue_address: null,
      capacity: 5000,
      registration_fee: 0,
      organization_id: null,
    });
    await page.reload();
    await page.locator("#event-list li", { hasText: "Старое мероприятие" })
      .getByRole("button", { name: "Редактировать" }).click();
    await page.getByLabel("Описание мероприятия").fill("Добавили описание");
    await page.getByLabel("Время начала", { exact: true }).fill("09:00");
    await page.getByRole("button", { name: "Сохранить изменения" }).click();
    assert.equal(events[1].description, null);
    await page.getByLabel("Время начала", { exact: true }).fill("");
    await page.getByRole("button", { name: "Сохранить изменения" }).click();
    await page.locator("#event-list li", { hasText: "Добавили описание" }).waitFor();
    assert.equal(events[1].description, "Добавили описание");
    assert.equal(events[1].start_time, null);
    assert.equal(events[1].end_time, null);
    assert.equal(events[1].starts_on, "2020-01-01");
    assert.equal(await page.locator("#start_time").getAttribute("required"), "");
    assert.equal(await page.locator("#description").evaluate(
      (node) => getComputedStyle(node).resize,
    ), "none");

    await page.setViewportSize({ width: 375, height: 812 });
    await page.getByRole("link", { name: "Запись на мероприятия", exact: true }).click();
    await page.getByRole("button", { name: "Записаться", exact: true }).click();
    await page.getByText("Заявка отправлена — ожидает подтверждения", { exact: true }).waitFor();
    assert.equal(signups, 1);
    await page.reload();
    await page.getByText("Заявка отправлена — ожидает подтверждения", { exact: true }).waitFor();
    assert.equal(await page.getByRole("button", { name: "Записаться", exact: true }).count(), 0);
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
    await page.getByLabel("Пароль", { exact: true }).fill("test-pass-123");
    await page.getByRole("button", { name: "Войти", exact: true }).click();
    await page.waitForURL("**/events");
    await page.locator("#workspace").waitFor({ state: "visible" });
    signedIn = false;
    await page.locator("#refresh-button").click();
    await page.waitForURL("**/login");
    assert.deepEqual(errors, []);
    console.log(
      "Browser smoke passed: auth, organizations, event create/edit/cancel, legacy editing, catalog signup/status, no resize handle, mobile layout; no JS errors.",
    );
  } finally {
    await browser.close();
  }
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
