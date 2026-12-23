"use strict";

const entity = document.getElementById("management").dataset.entity;
const models = {participants: "Participant", rooms: "Room", sections: "Section", talks: "Talk", organizations: "Organization", registrations: "Registration"};
const keys = {participants: ["participant_id"], rooms: ["room_id"], sections: ["conference_id", "section_no"], talks: ["talk_id"], organizations: ["organization_id"]};
const labels = {
  conference_id: "№ мероприятия", participant_id: "№ участника", room_id: "Зал", section_no: "Номер секции", talk_id: "№ доклада",
  organization_id: "№ организации", full_name: "Имя участника", email: "Email", organization: "Место работы",
  name: "Название", contact_email: "Контактный email", title: "Название", venue_address: "Адрес", room_name: "Название зала",
  capacity: "Вместимость", starts_at: "Начало", ends_at: "Окончание", speaker_id: "Докладчик", duration_minutes: "Длительность, мин",
  registered_at: "Дата записи", status: "Статус", fee_due: "Стоимость при записи, ₽", ticket_id: "№ билета", starts_on: "Дата начала",
  payment_id: "№ оплаты", refund_id: "№ возврата", amount: "Сумма, ₽", paid_at: "Оплачено", refunded_at: "Возвращено", reason: "Причина", issued_at: "Билет выдан",
  conference: "Мероприятие", talks: "Докладов", talk_minutes: "Минут докладов", available_minutes: "Минут в секции", fill_pct: "Заполнение, %",
  registrations: "Заявок", confirmed: "Подтверждено", pending_fees: "Ожидает оплаты, ₽", gross: "Оплаты, ₽", refunded: "Возвраты, ₽", net: "Итого, ₽",
  program_fill_pct: "Программа, %", empty_sections: "Пустых секций", day: "День", cancelled: "Отменено", cumulative: "Накоплено", change_from_previous_day: "Изменение за день",
  conferences: "Конференций", sections: "Секций", hours: "Часов", utilization_rank: "Место рейтинга", payments: "Оплат", revenue: "Выручка, ₽",
};
const statuses = {registered: "Ожидает подтверждения", confirmed: "Подтверждено", cancelled: "Отменено"};
const references = {conference_id: ["conferences", "conference_id", "title"], participant_id: ["participants", "participant_id", "full_name"], room_id: ["rooms", "room_id", "room_name"], speaker_id: ["participants", "participant_id", "full_name"]};
const form = document.getElementById("record-form");
const fields = document.getElementById("record-fields");
const message = document.getElementById("manage-message");
const table = document.getElementById("records");
const choice = document.getElementById("manage-choice");
const search = document.getElementById("manage-search");
const previous = document.getElementById("records-prev");
const next = document.getElementById("records-next");
let properties = {};
let editing = null;
let offset = 0;
let loading = 0;
let saving = false;
let started = false;

const keyOf = (row) => keys[entity].map((key) => row[key]).join(":");
const send = (url, method, payload) => request(url, {method, headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload)});

async function optionsFor(endpoint, key, label) {
  const rows = [];
  let page;
  do {
    page = await request(`/${endpoint}?limit=100&offset=${rows.length}`);
    rows.push(...page.items);
  } while (page.items.length && rows.length < page.total);
  return rows.map((row) => new Option(`${row[label]} (№${row[key]})`, row[key]));
}

async function buildForm() {
  if (!models[entity]) return;
  const spec = await request("/openapi.json");
  const schema = spec.components.schemas[models[entity]];
  properties = schema.properties;
  fields.replaceChildren();
  for (const [name, definition] of Object.entries(properties)) {
    const type = definition.anyOf?.find((item) => item.type !== "null") || definition;
    const label = element("label", "", labels[name] || name);
    label.htmlFor = `field-${name}`;
    const input = document.createElement(references[name] ? "select" : "input");
    input.id = `field-${name}`;
    input.name = name;
    input.required = schema.required?.includes(name) || false;
    if (references[name]) {
      input.append(new Option("Выберите…", ""), ...await optionsFor(...references[name]));
    } else {
      input.type = type.format === "date-time" ? "datetime-local" : type.type === "integer" ? "number" : name.includes("email") ? "email" : "text";
      if (type.maxLength) input.maxLength = type.maxLength;
      if (type.minLength) input.minLength = type.minLength;
      if (input.type === "number") {
        input.min = type.minimum ?? ((type.exclusiveMinimum ?? 0) + 1);
        input.max = type.maximum ?? 2147483647;
        input.step = 1;
      }
    }
    fields.append(label, input);
  }
  if (entity === "sections") fields.append(element("p", "hint", "Время секции вводится в часовом поясе вашего браузера и сохраняется с часовым поясом."));
  if (entity === "talks") fields.append(element("p", "hint", "Номер секции должен относиться к выбранному мероприятию. Секции доступны в соседнем разделе."));
  form.hidden = false;
}

function resetForm() {
  form.reset();
  editing = null;
  for (const input of fields.querySelectorAll("input,select")) input.disabled = false;
  document.getElementById("record-heading").textContent = entity === "registrations" ? "Записать участника" : "Новая запись";
}

function edit(row) {
  if (saving) return;
  resetForm();
  editing = keyOf(row);
  for (const name of Object.keys(properties)) {
    const input = form.elements.namedItem(name);
    let value = row[name] ?? "";
    if (input.type === "datetime-local" && value) {
      const date = new Date(value);
      value = new Date(date - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
    }
    if (input.tagName === "SELECT" && value && ![...input.options].some((option) => option.value === String(value)))
      input.add(new Option(`№${value}`, value));
    input.value = value;
    input.disabled = keys[entity].includes(name);
  }
  document.getElementById("record-heading").textContent = `Редактирование №${editing}`;
  form.scrollIntoView({behavior: "smooth"});
}

async function action(button, operation) {
  if (saving) return;
  saving = true;
  fields.disabled = true;
  button.disabled = true;
  try {
    await operation();
    showMessage(message, "Изменения сохранены.");
    await loadRows();
  } catch (error) {
    showMessage(message, error.message, true);
  } finally {
    saving = false;
    fields.disabled = false;
    button.disabled = false;
  }
}

function addButton(cell, title, handler) {
  const button = element("button", "text-button", title);
  button.type = "button";
  button.addEventListener("click", () => handler(button));
  cell.append(button);
}

function drawRows(rows) {
  table.replaceChildren();
  if (!rows.length) return;
  const priority = ["full_name", "title", "name", "room_name", "status", "fee_due", "ticket_id"];
  const columns = [...priority.filter((name) => name in rows[0]), ...Object.keys(rows[0]).filter((name) => !priority.includes(name) && !["owner_id", "user_id"].includes(name))];
  const head = element("tr", "");
  columns.forEach((name) => head.append(element("th", "", labels[name] || name)));
  if (keys[entity] || entity === "registrations") head.append(element("th", "", "Действия"));
  const thead = element("thead", ""); thead.append(head); table.append(thead);
  const body = element("tbody", "");
  for (const row of rows) {
    const tr = element("tr", "");
    for (const name of columns) {
      let value = row[name] ?? "—";
      if (name === "status") value = statuses[row[name]];
      else if (row[name] && name.endsWith("_at")) value = new Date(row[name]).toLocaleString("ru-RU");
      tr.append(element("td", "", value));
    }
    if (keys[entity] || entity === "registrations") {
      const cell = element("td", "row-actions");
      if (keys[entity] && (row.owner_id === undefined || row.owner_id === window.auth.user.user_id)) {
        addButton(cell, "Редактировать", () => edit(row));
        addButton(cell, "Удалить", (button) => {
          if (confirm(`Удалить запись №${keyOf(row)}? Связанные данные могут помешать удалению.`))
            action(button, () => request(`/${entity}/${keyOf(row)}`, {method: "DELETE"}));
        });
      }
      if (entity === "registrations") {
        const path = `/registrations/${row.conference_id}/${row.participant_id}`;
        if (row.status === "registered") addButton(cell, "Подтвердить и выдать билет", (button) => {
          if (confirm(`Подтвердить участие и учебную оплату ${row.fee_due} ₽? Реального списания денег нет.`))
            action(button, () => send(`${path}/confirm`, "POST", {amount: row.fee_due}));
        });
        if (row.status !== "cancelled") addButton(cell, "Отменить с возвратом", (button) => {
          const reason = prompt("Причина отмены (оплата, если она была, будет возвращена):");
          if (reason?.trim()) action(button, () => send(`${path}/cancel`, "POST", {reason: reason.trim()}));
        });
      }
      tr.append(cell);
    }
    body.append(tr);
  }
  table.append(body);
}

async function loadRows() {
  const requestId = ++loading;
  previous.disabled = next.disabled = true;
  let url = `/${entity}`;
  if (entity === "finance") url = `/finance/${choice.value}`;
  if (entity === "reports") url = choice.value === "sales" ? "/sales" : `/reports/${choice.value}`;
  const params = new URLSearchParams({limit: 20, offset});
  if (keys[entity]) params.set("q", search.value.trim());
  if (entity === "registrations" && choice.value) params.set("conference_id", choice.value);
  try {
    const data = await request(`${url}?${params}`);
    if (requestId !== loading) return;
    const rows = Array.isArray(data) ? data : data.items;
    drawRows(rows);
    previous.disabled = offset === 0;
    next.disabled = data.total === undefined ? rows.length < 20 : offset + rows.length >= data.total;
    document.getElementById("records-page").textContent = rows.length ? `${offset + 1}–${offset + rows.length}${data.total === undefined ? "" : ` из ${data.total}`}` : "Нет записей";
  } catch (error) {
    if (requestId === loading) showMessage(message, error.message, true);
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const payload = {};
  for (const [name, definition] of Object.entries(properties)) {
    const input = form.elements.namedItem(name);
    const value = input.value.trim();
    const type = definition.anyOf?.find((item) => item.type !== "null") || definition;
    payload[name] = !value ? null : type.type === "integer" ? Number(value) : type.format === "date-time" ? new Date(value).toISOString() : value;
  }
  await action(document.getElementById("record-save"), async () => {
    await send(editing ? `/${entity}/${editing}` : `/${entity}`, editing ? "PUT" : "POST", payload);
    resetForm();
  });
});
document.getElementById("record-cancel").addEventListener("click", () => {if (!saving) resetForm();});
document.getElementById("manage-refresh").addEventListener("click", () => loadRows());
search.addEventListener("change", () => {offset = 0; loadRows();});
choice.addEventListener("change", () => {offset = 0; loadRows();});
previous.addEventListener("click", () => {offset = Math.max(0, offset - 20); loadRows();});
next.addEventListener("click", () => {offset += 20; loadRows();});
document.getElementById("sales-refresh").addEventListener("click", (event) => action(event.target, () => request("/sales/refresh", {method: "POST"})));

function parseCsv(text) {
  const rows = []; let row = [], value = "", quoted = false;
  text = text.replace(/^\uFEFF/, "").replace(/\r\n/g, "\n");
  for (let i = 0; i < text.length; i++) {
    const char = text[i];
    if (char === '"') {
      if (quoted && text[i + 1] === '"') {value += '"'; i++;} else quoted = !quoted;
    } else if (!quoted && (char === "," || char === "\n")) {
      row.push(value); value = "";
      if (char === "\n") {rows.push(row); row = [];}
    } else value += char;
  }
  if (quoted) throw new Error("В CSV не закрыта кавычка.");
  if (value || row.length) rows.push([...row, value]);
  const header = rows.shift()?.map((name) => name.trim());
  if (!header?.includes("full_name") || !header.includes("email")) throw new Error("Нужны столбцы full_name и email.");
  return rows.filter((row) => row.some((value) => value.trim())).map((row) => Object.fromEntries(header.map((name, i) => [name, row[i]?.trim() || null])));
}
document.getElementById("import-button")?.addEventListener("click", (event) => action(event.target, async () => {
  const file = document.getElementById("import-file").files[0];
  if (!file) throw new Error("Выберите CSV-файл.");
  const rows = parseCsv(await file.text());
  if (!rows.length || rows.length > 500) throw new Error("В файле должно быть от 1 до 500 участников.");
  const result = await send("/participants/import", "POST", {rows});
  const rejected = result.rejected.map((row) => `Строка ${row.row + 1}: ${row.error === "23505" ? "такой email уже существует" : "проверьте значения полей"}.`);
  document.getElementById("import-result").textContent = `Добавлено: ${result.accepted.length}. Отклонено: ${result.rejected.length}.\n${rejected.join("\n")}`;
}));

async function start() {
  if (started || !window.auth.user) return;
  started = true;
  try {
    if (!keys[entity]) {
      search.hidden = true;
      document.querySelector('label[for="manage-search"]').hidden = true;
      choice.hidden = document.getElementById("manage-choice-label").hidden = false;
      if (entity === "finance") choice.append(new Option("Оплаты", "payments"), new Option("Возвраты", "refunds"), new Option("Билеты", "tickets"));
      if (entity === "registrations") {
        choice.append(new Option("Все мои мероприятия", ""), ...await optionsFor("conferences", "conference_id", "title"));
        document.getElementById("manage-hint").textContent = "Здесь заявки на ваши мероприятия. Подтверждение выдаёт билет и фиксирует учебную оплату; отмена освобождает место и оформляет возврат.";
      }
      if (entity === "reports") {
        const names = ["Участники и билеты", "Заполнение секций", "Финансы", "Динамика заявок", "Докладчики без подтверждения", "Постоянные участники", "Последние регистрации", "Загрузка залов"];
        (await request("/reports")).forEach((name, i) => choice.add(new Option(names[i] || name, name)));
        choice.add(new Option("Продажи по дням", "sales"));
        document.getElementById("sales-refresh").hidden = false;
      }
    }
    await buildForm();
    resetForm();
    await loadRows();
  } catch (error) {showMessage(message, error.message, true); started = false;}
}
window.addEventListener("authchange", () => {
  loading++; table.replaceChildren();
  if (window.auth.user) start();
});
window.auth.ready.then(start);
