"use strict";

const catalogList = document.getElementById("catalog-list");
const catalogMessage = document.getElementById("catalog-message");
const refreshCatalog = document.getElementById("refresh-catalog");
const catalogMore = document.getElementById("catalog-more");
const statuses = {
  registered: "Заявка отправлена — ожидает подтверждения",
  confirmed: "Участие подтверждено",
  cancelled: "Запись отменена",
};
let loaded = 0;
let listRequest = 0;

function catalogCard(event) {
  const card = element("li", "event-card catalog-card");
  const content = element("div", "event-content");
  const date = (value) => new Date(`${value}T00:00:00`).toLocaleDateString("ru-RU");
  const start = `${date(event.starts_on)} ${event.start_time?.slice(0, 5) || ""}`;
  const end = `${date(event.ends_on)} ${event.end_time?.slice(0, 5) || ""}`;
  content.append(
    element("h3", "", event.title),
    element("div", "event-meta", `${start} — ${end} (местное время)`),
    element("div", "event-meta", event.venue_address || "Место уточняется"),
    element("div", "event-meta", event.organization_name || "Организатор не указан"),
    element("p", "catalog-description", event.description || "Описание пока не добавлено"),
    element("div", "event-meta", `Свободных мест: ${event.available_seats} из ${event.capacity}`),
    element("div", "event-price", Number(event.registration_fee) === 0
      ? "Бесплатное участие"
      : `${Number(event.registration_fee).toLocaleString("ru-RU")} ₽`),
  );
  const status = element("p", "hint", statuses[event.registration_status] || "");
  status.setAttribute("role", "status");
  const button = element("button", "text-button", "Записаться");
  button.type = "button";
  button.hidden = !!event.registration_status;
  button.disabled = event.available_seats === 0;
  if (button.disabled) button.textContent = "Мест нет";
  button.addEventListener("click", async () => {
    button.disabled = true;
    try {
      const signup = await request(`/catalog/events/${event.conference_id}/signup`, { method: "POST" });
      showMessage(status, statuses[signup.status]);
      button.hidden = true;
    } catch (error) {
      showMessage(status, error.message, true);
      button.disabled = false;
    }
  });
  content.append(status, button);
  card.append(content);
  return card;
}

async function loadCatalog(append = false) {
  const requestId = ++listRequest;
  refreshCatalog.disabled = catalogMore.disabled = true;
  showMessage(catalogMessage, "Загружаем мероприятия…");
  try {
    const data = await request(`/catalog/events?limit=20&offset=${append ? loaded : 0}`);
    if (requestId !== listRequest) return;
    if (!append) {
      catalogList.replaceChildren();
      loaded = 0;
    }
    data.items.forEach((event) => catalogList.append(catalogCard(event)));
    loaded += data.items.length;
    catalogMore.hidden = loaded >= data.total;
    catalogMessage.hidden = data.total > 0;
    if (!data.total) showMessage(catalogMessage, "Предстоящих мероприятий пока нет.");
  } catch (error) {
    if (requestId === listRequest) showMessage(catalogMessage, error.message, true);
  } finally {
    if (requestId === listRequest) refreshCatalog.disabled = catalogMore.disabled = false;
  }
}

refreshCatalog.addEventListener("click", () => loadCatalog());
catalogMore.addEventListener("click", () => loadCatalog(true));
window.addEventListener("authchange", () => {
  listRequest += 1;
  loaded = 0;
  catalogList.replaceChildren();
  catalogMore.hidden = true;
  if (window.auth.user) loadCatalog();
});
window.auth.ready.then(() => {
  if (window.auth.user && listRequest === 0) loadCatalog();
});
