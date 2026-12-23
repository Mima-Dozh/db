"use strict";

// Общие функции страниц: сообщения, запросы и текущая сессия.
function showMessage(element, text, error = false) {
  element.textContent = text;
  element.classList.toggle("error", error);
  element.classList.toggle("success", !error);
  element.hidden = false;
}

function element(tag, className, text) {
  const node = document.createElement(tag);
  node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

async function request(url, options = {}) {
  const isAuthRequest = url.startsWith("/auth/");
  const generation = window.auth.generation;
  if (!isAuthRequest && !window.auth.user)
    throw new Error("Войдите в аккаунт.");
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 15000);
  let response;
  try {
    response = await fetch(url, {
      ...options,
      credentials: "same-origin",
      signal: controller.signal,
      headers: {
        ...options.headers,
        "X-Requested-With": "conference-app",
        "X-CSRF-Token": window.auth.csrf,
      },
    });
  } catch {
    throw new Error(
      "Нет связи с сервером. Проверьте подключение. Если вы сохраняли данные, обновите список перед повторной отправкой.",
    );
  } finally {
    clearTimeout(timeout);
  }
  const data =
    response.status === 204 ? null : await response.json().catch(() => null);
  if (generation !== window.auth.generation)
    throw new Error("Аккаунт изменился. Обновите данные.");
  if (!response.ok) {
    if (response.status === 401 && !isAuthRequest)
      window.auth.setIdentity(null);
    let message =
      typeof data?.detail === "string"
        ? data.detail
        : "Не удалось выполнить запрос. Попробуйте позже.";
    if (response.status === 422) {
      if (isAuthRequest)
        message =
          "Проверьте имя, email и пароль. Для регистрации нужно от 8 до 14 символов.";
      else if (url.startsWith("/organizations"))
        message = "Проверьте название организации и контактный email.";
      else if (!url.startsWith("/conferences"))
        message = "Проверьте обязательные поля, формат значений и выбранные связанные записи.";
      else
        message =
          "Проверьте название, описание, место, вместимость, организатора, даты и время. Стоимость участия: от 0 до 1 000 000 ₽, не больше двух знаков после запятой.";
    }
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }
  if (data === null && response.status !== 204)
    throw new Error(
      "Сервер вернул неожиданный ответ. Обновите список перед повторной отправкой.",
    );
  return data;
}

window.auth = {
  user: null,
  csrf: "",
  generation: 0,
  setIdentity(identity) {
    this.user = identity?.user || null;
    this.csrf = identity?.csrf_token || "";
    this.generation += 1;
    const workspace = document.getElementById("workspace");
    if (workspace) workspace.hidden = !identity;
    document.getElementById("logout-button").hidden = !identity;
    document.getElementById("account-name").textContent =
      identity?.user.name || "Кабинет организатора";
    window.dispatchEvent(new Event("authchange"));
    const privatePage = document.body.dataset.private === "true";
    if (!identity && privatePage) window.location.replace("/login");
    if (identity && !privatePage) window.location.replace("/events");
  },
};

async function logout() {
  const button = document.getElementById("logout-button");
  button.disabled = true;
  try {
    await request("/auth/logout", { method: "POST" });
    window.auth.setIdentity(null);
  } catch (error) {
    if (error.status === 401) window.auth.setIdentity(null);
    else {
      // Не скрываем кабинет, пока сервер не подтвердил завершение сессии.
      button.textContent = "Повторить выход";
      button.title = error.message;
    }
  } finally {
    button.disabled = false;
  }
}

document.getElementById("logout-button").addEventListener("click", logout);
window.addEventListener("pageshow", (event) => {
  if (event.persisted) window.location.reload();
});
window.auth.ready = request("/auth/me")
  .then((identity) => {
    const message = document.getElementById("session-message");
    if (message) message.hidden = true;
    window.auth.setIdentity(identity);
  })
  .catch((error) => {
    if (error.status === 401) window.auth.setIdentity(null);
    else {
      const message =
        document.getElementById("session-message") ||
        document.getElementById("auth-message");
      showMessage(
        message,
        `${error.message} Обновите страницу, чтобы повторить проверку.`,
        true,
      );
    }
  });
