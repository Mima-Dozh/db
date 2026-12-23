"use strict";

const form = document.getElementById("event-form");
const titleInput = document.getElementById("title");
const startsInput = document.getElementById("starts_on");
const endsInput = document.getElementById("ends_on");
const submitButton = document.getElementById("submit-button");
const submitLabel = document.getElementById("submit-label");
const formMessage = document.getElementById("form-message");
const listMessage = document.getElementById("list-message");
const eventList = document.getElementById("event-list");
const eventCount = document.getElementById("event-count");
const refreshButton = document.getElementById("refresh-button");
const moreButton = document.getElementById("more-button");
const organizationSelect = document.getElementById("organization_id");
const organizationStatus = document.getElementById("organization-status");
const refreshOrganizations = document.getElementById("refresh-organizations");
let organizations = new Map();
let organizationRequest = 0;
const dateFormat = new Intl.DateTimeFormat("ru-RU", {
  day: "numeric",
  month: "short",
  year: "numeric",
});
const monthFormat = new Intl.DateTimeFormat("ru-RU", { month: "short" });
const moneyFormat = new Intl.NumberFormat("ru-RU", {
  style: "currency",
  currency: "RUB",
  maximumFractionDigits: 2,
});
let saving = false;
let listRequest = 0;
let loaded = 0;

function validateForm() {
  titleInput.setCustomValidity(
    titleInput.value.trim() ? "" : "Введите название мероприятия.",
  );
  const reversed =
    startsInput.value && endsInput.value && endsInput.value < startsInput.value;
  endsInput.setCustomValidity(
    reversed ? "Дата окончания не может быть раньше даты начала." : "",
  );
}
form.addEventListener("input", validateForm);

function eventCard(event) {
  // Parse calendar dates in local time to avoid shifting the date across time zones.
  const start = new Date(`${event.starts_on}T00:00:00`);
  const end = new Date(`${event.ends_on}T00:00:00`);
  const card = element("li", "event-card");
  const badge = element("div", "date-badge");
  badge.setAttribute("aria-hidden", "true");
  badge.append(
    element("strong", "", start.getDate()),
    element("span", "", monthFormat.format(start)),
  );
  const content = element("div", "event-content");
  const dates =
    event.starts_on === event.ends_on
      ? dateFormat.format(start)
      : `${dateFormat.format(start)} — ${dateFormat.format(end)}`;
  const price = Number(event.registration_fee);
  content.append(
    element("h3", "", event.title),
    element("div", "event-meta", dates),
    element(
      "span",
      "event-price",
      price === 0 ? "Бесплатное участие" : moneyFormat.format(price),
    ),
  );
  if (event.organization_id !== null && event.organization_id !== undefined) {
    const organizer = element("div", "event-meta organizer-name");
    organizer.dataset.organizationId = event.organization_id;
    organizer.textContent =
      organizations.get(String(event.organization_id)) ||
      `Организация №${event.organization_id}`;
    content.append(organizer);
  }
  card.append(badge, content);
  return card;
}

async function loadEvents(append = false) {
  const requestId = ++listRequest;
  refreshButton.disabled = true;
  moreButton.disabled = true;
  showMessage(listMessage, "Загружаем мероприятия…");
  try {
    const data = await request(
      `/conferences?sort=conference_id&descending=true&limit=5&offset=${append ? loaded : 0}`,
    );
    if (requestId !== listRequest) return;
    if (!append) {
      eventList.replaceChildren();
      loaded = 0;
    }
    data.items.forEach((event) => eventList.append(eventCard(event)));
    loaded += data.items.length;
    eventCount.textContent = data.total;
    eventCount.hidden = false;
    moreButton.hidden = loaded >= data.total;
    if (data.total === 0)
      showMessage(
        listMessage,
        "Здесь появится ваше первое мероприятие. Заполните форму, чтобы создать его.",
      );
    else listMessage.hidden = true;
  } catch (error) {
    if (requestId !== listRequest) return;
    showMessage(listMessage, error.message, true);
  } finally {
    if (requestId === listRequest) {
      refreshButton.disabled = false;
      moreButton.disabled = false;
    }
  }
}

async function submitEvent(event) {
  event.preventDefault();
  if (saving) return;
  validateForm();
  if (!form.reportValidity()) return;
  saving = true;
  submitButton.disabled = true;
  submitLabel.textContent = "Сохраняем…";
  formMessage.hidden = true;
  const payload = {
    title: titleInput.value.trim(),
    starts_on: startsInput.value,
    ends_on: endsInput.value,
    registration_fee: document.getElementById("registration_fee").value,
    organization_id: organizationSelect.value
      ? Number(organizationSelect.value)
      : null,
  };
  // Keep the submitted values stable while the request is in flight.
  const inputs = [...form.querySelectorAll("input, select")];
  inputs.forEach((input) => {
    input.disabled = true;
  });
  try {
    const created = await request("/conferences", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    form.reset();
    titleInput.setCustomValidity("");
    endsInput.setCustomValidity("");
    showMessage(
      formMessage,
      `Мероприятие «${created.title}» создано. Номер: ${created.conference_id}.`,
    );
    formMessage.focus();
    await loadEvents();
  } catch (error) {
    showMessage(formMessage, error.message, true);
    formMessage.focus();
  } finally {
    inputs.forEach((input) => {
      input.disabled = false;
    });
    saving = false;
    submitButton.disabled = false;
    submitLabel.textContent = "Создать мероприятие";
  }
}

form.addEventListener("submit", submitEvent);
refreshButton.addEventListener("click", () => loadEvents());
moreButton.addEventListener("click", () => loadEvents(true));

async function loadOrganizations() {
  const selectedId = organizationSelect.value;
  const requestId = ++organizationRequest;
  refreshOrganizations.disabled = true;
  organizationStatus.textContent = "Загружаем организации…";
  try {
    const rows = [];
    let data;
    do {
      data = await request(
        `/organizations?sort=organization_id&limit=100&offset=${rows.length}`,
      );
      if (requestId !== organizationRequest) return;
      rows.push(...data.items);
    } while (data.items.length > 0 && rows.length < data.total);
    organizations = new Map(
      rows.map((row) => [String(row.organization_id), row.name]),
    );
    organizationSelect.replaceChildren(new Option("Не указан", ""));
    rows.forEach((row) =>
      organizationSelect.add(new Option(row.name, String(row.organization_id))),
    );
    organizationSelect.value = organizations.has(String(selectedId))
      ? String(selectedId)
      : "";
    organizationStatus.textContent = rows.length
      ? "Выберите организатора. Новую организацию можно добавить в разделе «Организации»."
      : "Организаций пока нет. Добавьте первую в разделе «Организации».";
    document.querySelectorAll(".organizer-name").forEach((node) => {
      node.textContent =
        organizations.get(node.dataset.organizationId) ||
        `Организация №${node.dataset.organizationId}`;
    });
  } catch (error) {
    if (requestId !== organizationRequest) return;
    organizationStatus.textContent = `Не удалось обновить организации. ${error.message}`;
  } finally {
    if (requestId === organizationRequest) {
      organizationSelect.disabled = saving;
      refreshOrganizations.disabled = false;
    }
  }
}

refreshOrganizations.addEventListener("click", () => loadOrganizations());
function accountChanged() {
  listRequest += 1;
  organizationRequest += 1;
  eventList.replaceChildren();
  eventCount.hidden = true;
  moreButton.hidden = true;
  organizations.clear();
  loaded = 0;
  form.reset();
  formMessage.hidden = true;
  titleInput.setCustomValidity("");
  endsInput.setCustomValidity("");
  organizationSelect.replaceChildren(new Option("Не указан", ""));
  if (window.auth.user) {
    loadOrganizations();
    loadEvents();
  }
}
window.addEventListener("authchange", accountChanged);

window.auth.ready.then(() => {
  if (window.auth.user && listRequest === 0) accountChanged();
});
