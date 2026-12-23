"use strict";

const form = document.getElementById("auth-form");
const nameInput = document.getElementById("account-full-name");
const emailInput = document.getElementById("account-email");
const passwordInput = document.getElementById("account-password");
const confirmInput = document.getElementById("account-confirm");
const submitButton = document.getElementById("auth-submit");
const message = document.getElementById("auth-message");
const isRegistration = form.dataset.mode === "register";
let saving = false;

function validateAccount() {
  if (!isRegistration) return;
  nameInput.setCustomValidity(nameInput.value.trim() ? "" : "Введите имя.");
  confirmInput.setCustomValidity(
    passwordInput.value === confirmInput.value ? "" : "Пароли не совпадают.",
  );
}

async function submitAccount(event) {
  event.preventDefault();
  if (saving) return;
  validateAccount();
  if (!form.reportValidity()) return;
  saving = true;
  submitButton.disabled = true;
  message.hidden = true;
  const payload = {
    email: emailInput.value.trim(),
    password: passwordInput.value,
  };
  if (isRegistration) payload.name = nameInput.value.trim();
  try {
    const identity = await request(`/auth/${form.dataset.mode}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    form.reset();
    window.auth.setIdentity(identity);
  } catch (error) {
    showMessage(message, error.message, true);
    message.focus();
  } finally {
    saving = false;
    submitButton.disabled = false;
  }
}

form.addEventListener("input", validateAccount);
form.addEventListener("submit", submitAccount);
window.auth.ready.then(() => {
  submitButton.disabled = false;
});
