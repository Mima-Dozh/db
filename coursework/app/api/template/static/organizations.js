"use strict";

const form = document.getElementById("organization-form");
const nameInput = document.getElementById("organization-name");
const emailInput = document.getElementById("organization-email");
const submitButton = document.getElementById("organization-submit");
const formMessage = document.getElementById("organization-message");
const listMessage = document.getElementById("list-message");
const organizationList = document.getElementById("organization-list");
const refreshButton = document.getElementById("refresh-organizations");
const moreButton = document.getElementById("more-button");
let saving = false;
let listRequest = 0;
let loaded = 0;

function validateOrganization() {
  nameInput.setCustomValidity(
    nameInput.value.trim() ? "" : "Введите название организации.",
  );
}

function organizationCard(organization) {
  const card = element("li", "organization-card-item");
  card.append(element("h3", "", organization.name));
  card.append(
    element(
      "p",
      "event-meta",
      organization.contact_email || "Контактный email не указан",
    ),
  );
  return card;
}

async function loadOrganizations(append = false) {
  const requestId = ++listRequest;
  refreshButton.disabled = true;
  moreButton.disabled = true;
  showMessage(listMessage, "Загружаем организации…");
  try {
    const data = await request(
      `/organizations?sort=organization_id&descending=true&limit=20&offset=${append ? loaded : 0}`,
    );
    if (requestId !== listRequest) return;
    if (!append) {
      organizationList.replaceChildren();
      loaded = 0;
    }
    data.items.forEach((organization) =>
      organizationList.append(organizationCard(organization)),
    );
    loaded += data.items.length;
    moreButton.hidden = loaded >= data.total;
    if (data.total === 0)
      showMessage(
        listMessage,
        "Организаций пока нет. Создайте первую с помощью формы.",
      );
    else listMessage.hidden = true;
  } catch (error) {
    if (requestId === listRequest)
      showMessage(listMessage, error.message, true);
  } finally {
    if (requestId === listRequest) {
      refreshButton.disabled = false;
      moreButton.disabled = false;
    }
  }
}

async function submitOrganization(event) {
  event.preventDefault();
  if (saving) return;
  validateOrganization();
  if (!form.reportValidity()) return;
  saving = true;
  submitButton.disabled = true;
  submitButton.textContent = "Сохраняем…";
  formMessage.hidden = true;
  const inputs = [...form.querySelectorAll("input")];
  inputs.forEach((input) => {
    input.disabled = true;
  });
  try {
    const created = await request("/organizations", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: nameInput.value.trim(),
        contact_email: emailInput.value.trim() || null,
      }),
    });
    form.reset();
    nameInput.setCustomValidity("");
    showMessage(
      formMessage,
      `Организация «${created.name}» создана. Теперь её можно выбрать на странице мероприятий.`,
    );
    formMessage.focus();
    await loadOrganizations();
  } catch (error) {
    showMessage(formMessage, error.message, true);
    formMessage.focus();
  } finally {
    inputs.forEach((input) => {
      input.disabled = false;
    });
    saving = false;
    submitButton.disabled = false;
    submitButton.textContent = "Создать организацию";
  }
}

function accountChanged() {
  listRequest += 1;
  loaded = 0;
  organizationList.replaceChildren();
  moreButton.hidden = true;
  form.reset();
  nameInput.setCustomValidity("");
  formMessage.hidden = true;
  if (window.auth.user) loadOrganizations();
}

form.addEventListener("input", validateOrganization);
form.addEventListener("submit", submitOrganization);
refreshButton.addEventListener("click", () => loadOrganizations());
moreButton.addEventListener("click", () => loadOrganizations(true));
window.addEventListener("authchange", accountChanged);
window.auth.ready.then(() => {
  if (window.auth.user && listRequest === 0) accountChanged();
});
