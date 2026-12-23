"use strict";

const form = document.getElementById("event-form");
const titleInput = document.getElementById("title");
const descriptionInput = document.getElementById("description");
const venueInput = document.getElementById("venue_address");
const capacityInput = document.getElementById("capacity");
const formTitle = document.getElementById("form-title");
const formCaption = document.getElementById("form-caption");
const cancelEdit = document.getElementById("cancel-edit");
const startsInput = document.getElementById("starts_on");
const endsInput = document.getElementById("ends_on");
const startTimeInput = document.getElementById("start_time");
const endTimeInput = document.getElementById("end_time");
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
let editingId = null;
let listRequest = 0;
let loaded = 0;

function validateForm() {
  const timeRequired = editingId === null || !!(startTimeInput.value || endTimeInput.value);
  startTimeInput.required = endTimeInput.required = timeRequired;
  titleInput.setCustomValidity(
    titleInput.value.trim() ? "" : "Введите название мероприятия.",
  );
  const reversed =
    startsInput.value && endsInput.value && endsInput.value < startsInput.value;
  endsInput.setCustomValidity(
    reversed ? "Дата окончания не может быть раньше даты начала." : "",
  );
  const invalidTime =
    startsInput.value &&
    endsInput.value &&
    startTimeInput.value &&
    endTimeInput.value &&
    `${endsInput.value}T${endTimeInput.value}` <=
      `${startsInput.value}T${startTimeInput.value}`;
  endTimeInput.setCustomValidity(
    invalidTime ? "Окончание мероприятия должно быть позже начала." : "",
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
  let dates =
    event.starts_on === event.ends_on
      ? dateFormat.format(start)
      : `${dateFormat.format(start)} — ${dateFormat.format(end)}`;
  if (event.start_time && event.end_time) {
    const startTime = event.start_time.slice(0, 5);
    const endTime = event.end_time.slice(0, 5);
    dates =
      event.starts_on === event.ends_on
        ? `${dateFormat.format(start)}, ${startTime}–${endTime}`
        : `${dateFormat.format(start)}, ${startTime} — ${dateFormat.format(end)}, ${endTime}`;
  }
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
  if (event.venue_address)
    content.append(element("div", "event-meta", event.venue_address));
  if (event.capacity !== undefined && event.capacity !== null)
    content.append(element("div", "event-meta", `Мест: ${event.capacity}`));
  if (event.description)
    content.append(element("p", "event-description", event.description));
  const editButton = element("button", "text-button", "Редактировать");
  editButton.type = "button";
  editButton.addEventListener("click", () => editEvent(event));
  content.append(editButton);
  const deleteButton = element("button", "text-button", "Удалить");
  deleteButton.type = "button";
  deleteButton.addEventListener("click", async () => {
    if (saving || !confirm(`Удалить мероприятие «${event.title}»? Связанные заявки и программа будут удалены; оплаты могут запретить удаление.`)) return;
    deleteButton.disabled = true;
    try {
      await request(`/conferences/${event.conference_id}`, {method: "DELETE"});
      if (editingId === event.conference_id) resetEventForm();
      await loadEvents();
    } catch (error) {
      showMessage(listMessage, error.message, true);
      deleteButton.disabled = false;
    }
  });
  content.append(deleteButton);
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

function resetEventForm() {
  form.reset();
  editingId = null;
  formTitle.textContent = "Создать мероприятие";
  formCaption.textContent = "НОВОЕ СОБЫТИЕ";
  submitLabel.textContent = "Создать мероприятие";
  cancelEdit.hidden = true;
  startTimeInput.required = endTimeInput.required = true;
  titleInput.setCustomValidity("");
  endsInput.setCustomValidity("");
  endTimeInput.setCustomValidity("");
}

function editEvent(event) {
  if (saving) return;
  resetEventForm();
  editingId = event.conference_id;
  for (const input of form.querySelectorAll("input[name], textarea[name]")) {
    input.value = event[input.name] ?? "";
  }
  const organizerId =
    event.organization_id == null ? "" : String(event.organization_id);
  if (
    organizerId &&
    ![...organizationSelect.options].some(
      (option) => option.value === organizerId,
    )
  )
    organizationSelect.add(
      new Option(`Организация №${organizerId}`, organizerId),
    );
  organizationSelect.value = organizerId;
  validateForm();
  formTitle.textContent = "Редактировать мероприятие";
  formCaption.textContent = `МЕРОПРИЯТИЕ №${editingId}`;
  submitLabel.textContent = "Сохранить изменения";
  cancelEdit.hidden = false;
  formMessage.hidden = true;
  form.scrollIntoView({ behavior: "smooth", block: "start" });
  titleInput.focus({ preventScroll: true });
}

cancelEdit.addEventListener("click", () => {
  if (saving) return;
  resetEventForm();
  formMessage.hidden = true;
});

async function submitEvent(event) {
  event.preventDefault();
  if (saving) return;
  validateForm();
  if (!form.reportValidity()) return;
  const currentId = editingId;
  saving = true;
  cancelEdit.disabled = true;
  submitButton.disabled = true;
  submitLabel.textContent = "Сохраняем…";
  formMessage.hidden = true;
  const payload = {
    title: titleInput.value.trim(),
    description: descriptionInput.value.trim() || null,
    venue_address: venueInput.value.trim() || null,
    capacity: Number(capacityInput.value),
    starts_on: startsInput.value,
    ends_on: endsInput.value,
    start_time: startTimeInput.value || null,
    end_time: endTimeInput.value || null,
    registration_fee: document.getElementById("registration_fee").value,
    organization_id: organizationSelect.value
      ? Number(organizationSelect.value)
      : null,
  };
  // Keep the submitted values stable while the request is in flight.
  const inputs = [...form.querySelectorAll("input, select, textarea")];
  inputs.forEach((input) => {
    input.disabled = true;
  });
  try {
    const created = await request(
      currentId === null ? "/conferences" : `/conferences/${currentId}`,
      {
        method: currentId === null ? "POST" : "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      },
    );
    resetEventForm();
    showMessage(
      formMessage,
      `Мероприятие «${created.title}» ${currentId === null ? "создано" : "обновлено"}. Номер: ${created.conference_id}.`,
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
    cancelEdit.disabled = false;
    submitLabel.textContent =
      editingId === null ? "Создать мероприятие" : "Сохранить изменения";
  }
}

form.addEventListener("submit", submitEvent);
refreshButton.addEventListener("click", () => loadEvents());
moreButton.addEventListener("click", () => loadEvents(true));

async function loadOrganizations() {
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
    const selectedId = organizationSelect.value;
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
  resetEventForm();
  formMessage.hidden = true;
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
