// Run only against `scripts/verify.py --serve`: it owns a disposable database.
const assert = require("node:assert/strict");
const {chromium} = require("playwright");

(async () => {
  const base = process.env.BASE_URL;
  if (!base?.includes("coursework-ui-test:8765")) throw new Error("Use the disposable coursework-ui-test server.");
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM_PATH, args: ["--no-sandbox"]});
  const errors = [];
  const page = await browser.newPage();
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("dialog", (dialog) => dialog.accept(dialog.type() === "prompt" ? "Изменились планы" : undefined));
  const stamp = Date.now();
  const conferenceTitle = `Живая проверка ${stamp}`;
  async function register(target, suffix) {
    await target.goto(`${base}/register`);
    await target.getByLabel("Ваше имя").fill(`Проверка ${suffix}`);
    await target.getByLabel("Email", {exact: true}).fill(`ui-${stamp}-${suffix}@example.org`);
    await target.getByLabel("Пароль", {exact: true}).fill("test-pass-123");
    await target.getByLabel("Повторите пароль").fill("test-pass-123");
    await target.getByRole("button", {name: "Зарегистрироваться"}).click();
    await target.waitForURL("**/events");
    await target.locator("#workspace").waitFor({state: "visible"});
  }
  async function manage(name) {
    await page.goto(`${base}/manage/${name}`);
    await page.locator("#records-page").filter({hasText: /из|Нет записей|\d/}).waitFor();
  }
  async function save(path) {
    const response = page.waitForResponse((response) => response.url().endsWith(path) && ["POST", "PUT"].includes(response.request().method()));
    await page.getByRole("button", {name: "Сохранить", exact: true}).click();
    const result = await response;
    assert.ok(result.ok(), await result.text());
    await page.getByText("Изменения сохранены.", {exact: true}).waitFor();
    return result.json();
  }
  try {
    await register(page, "organizer");
    await page.getByRole("link", {name: "Организации", exact: true}).click();
    await page.getByLabel("Название", {exact: true}).fill("Организация для проверки");
    const organization = await save("/organizations");
    await page.getByRole("cell", {name: "Организация для проверки", exact: true}).waitFor();
    await manage("organizations");
    await page.getByRole("button", {name: "Редактировать", exact: true}).click();
    await page.getByLabel("Название", {exact: true}).fill("Обновлённая организация");
    await save(`/organizations/${organization.organization_id}`);
    await page.getByRole("cell", {name: "Обновлённая организация", exact: true}).waitFor();
    await page.getByRole("link", {name: "Организации", exact: true}).click();
    await page.getByRole("cell", {name: "Обновлённая организация", exact: true}).waitFor();
    await page.getByRole("button", {name: "Удалить", exact: true}).click();
    await page.getByText("Нет записей", {exact: true}).waitFor();
    await page.goto(`${base}/events`);
    await page.getByLabel("Название мероприятия").fill(conferenceTitle);
    await page.getByLabel("Описание мероприятия").fill("Проверка интерфейса с настоящей тестовой базой");
    await page.getByLabel("Дата начала").fill("2029-01-01");
    await page.getByLabel("Дата окончания").fill("2029-01-01");
    await page.getByLabel("Время начала", {exact: true}).fill("09:00");
    await page.getByLabel("Время окончания", {exact: true}).fill("18:00");
    await page.locator("#registration_fee").fill("100");
    const created = page.waitForResponse((response) => response.url().endsWith("/conferences") && response.request().method() === "POST");
    await page.getByRole("button", {name: "Создать мероприятие", exact: true}).click();
    const conference = await (await created).json();
    assert.ok(conference.conference_id);
    await manage("participants");
    await page.getByLabel("Имя участника", {exact: true}).fill("Докладчик");
    await page.getByLabel("Email", {exact: true}).fill(`speaker-${stamp}@example.org`);
    const participant = await save("/participants");
    await page.getByRole("button", {name: "Редактировать", exact: true}).click();
    await page.getByLabel("Имя участника", {exact: true}).fill("Докладчик обновлён");
    await save(`/participants/${participant.participant_id}`);
    await page.getByRole("cell", {name: "Докладчик обновлён", exact: true}).waitFor();
    await page.locator("#import-file").setInputFiles({name: "people.csv", mimeType: "text/csv", buffer: Buffer.from('full_name,email,organization\n"Имя, с запятой",csv-' + stamp + '@example.org,Компания\n')});
    await page.locator("summary").click();
    await page.getByRole("button", {name: "Импортировать", exact: true}).click();
    await page.getByRole("cell", {name: "Имя, с запятой", exact: true}).waitFor();
    await manage("rooms");
    await page.getByLabel("Адрес", {exact: true}).fill("Москва");
    await page.getByLabel("Название зала", {exact: true}).fill("Главный зал");
    await page.getByLabel("Вместимость", {exact: true}).fill("100");
    const room = await save("/rooms");
    await manage("sections");
    await page.getByLabel("№ мероприятия", {exact: true}).selectOption(String(conference.conference_id));
    await page.getByLabel("Номер секции", {exact: true}).fill("1");
    await page.getByLabel("Название", {exact: true}).fill("Основная секция");
    await page.getByLabel("Зал", {exact: true}).selectOption(String(room.room_id));
    await page.getByLabel("Начало", {exact: true}).fill("2029-01-01T10:00");
    await page.getByLabel("Окончание", {exact: true}).fill("2029-01-01T12:00");
    await save("/sections");
    await manage("talks");
    await page.getByLabel("№ мероприятия", {exact: true}).selectOption(String(conference.conference_id));
    await page.getByLabel("Номер секции", {exact: true}).fill("1");
    await page.getByLabel("Докладчик", {exact: true}).selectOption(String(participant.participant_id));
    await page.getByLabel("Название", {exact: true}).fill("Доклад о базах данных");
    await page.getByLabel("Длительность, мин", {exact: true}).fill("30");
    await save("/talks");
    await manage("registrations");
    await page.getByLabel("№ мероприятия", {exact: true}).selectOption(String(conference.conference_id));
    await page.getByLabel("№ участника", {exact: true}).selectOption(String(participant.participant_id));
    await save("/registrations");
    await page.getByRole("button", {name: "Подтвердить и выдать билет", exact: true}).click();
    await page.getByRole("cell", {name: "Подтверждено", exact: true}).waitFor();
    await manage("finance");
    await page.getByRole("cell", {name: conferenceTitle, exact: true}).waitFor();
    await page.locator("#manage-choice").selectOption("tickets");
    await page.getByRole("columnheader", {name: "Билет выдан", exact: true}).waitFor();
    await manage("registrations");
    await page.getByRole("button", {name: "Отменить с возвратом", exact: true}).click();
    await page.getByRole("cell", {name: "Отменено", exact: true}).waitFor();
    await manage("finance");
    await page.locator("#manage-choice").selectOption("refunds");
    await page.getByRole("cell", {name: "Изменились планы", exact: true}).waitFor();
    await manage("reports");
    for (const value of await page.locator("#manage-choice option").evaluateAll((nodes) => nodes.map((node) => node.value))) {
      await page.locator("#manage-choice").selectOption(value);
      await page.waitForLoadState("networkidle");
      assert.equal(await page.locator("#manage-message.error").count(), 0);
    }
    await page.getByRole("button", {name: "Пересчитать продажи"}).click();
    await page.getByText("Изменения сохранены.", {exact: true}).waitFor();
    const other = await browser.newPage();
    await register(other, "attendee");
    for (const entity of ["payments", "refunds", "tickets"]) {
      const response = await other.request.get(`${base}/finance/${entity}`);
      assert.deepEqual(await response.json(), []);
    }
    await other.goto(`${base}/catalog`);
    const event = other.locator("#catalog-list li", {hasText: conferenceTitle});
    while (await event.count() === 0) {
      await other.locator("#catalog-more").click();
      await other.waitForLoadState("networkidle");
    }
    await event.getByRole("button", {name: "Записаться", exact: true}).click();
    await event.getByText("Заявка отправлена — ожидает подтверждения", {exact: true}).waitFor();
    await manage("registrations");
    await page.getByRole("cell", {name: "Проверка attendee", exact: true}).waitFor();
    await page.setViewportSize({width: 375, height: 812});
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
    await page.screenshot({path: "/tmp/coursework-management.png", fullPage: true});
    assert.deepEqual(errors, []);
    console.log("Live database browser checks passed: CRUD, CSV, program, registration, payment, ticket, refund, reports, attendee visibility, finance isolation, mobile.");
  } finally {await browser.close();}
})().catch((error) => {console.error(error); process.exitCode = 1;});
