(function () {
  function getCookie(name) {
    const prefix = name + "=";
    const cookie = document.cookie
      .split("; ")
      .find(function (entry) {
        return entry.indexOf(prefix) === 0;
      });
    return cookie ? decodeURIComponent(cookie.slice(prefix.length)) : null;
  }

  window.apiFetch = function (url, options) {
    const requestOptions = options || {};
    const suppressAuthRedirect = requestOptions.suppressAuthRedirect === true;
    const fetchOptions = { ...requestOptions };
    delete fetchOptions.suppressAuthRedirect;
    const headers = new Headers(requestOptions.headers || {});
    const method = (requestOptions.method || "GET").toUpperCase();
    let body = requestOptions.body;

    if (requestOptions.json !== undefined) {
      headers.set("Content-Type", "application/json");
      body = JSON.stringify(requestOptions.json);
    }

    if (method !== "GET" && method !== "HEAD" && method !== "OPTIONS") {
      const csrfToken = getCookie("csrf_access_token");
      if (csrfToken) {
        headers.set("X-CSRF-TOKEN", csrfToken);
      }
    }

    return fetch(url, {
      ...fetchOptions,
      body: body,
      headers: headers,
      credentials: "same-origin",
    }).then(function (response) {
      if (
        response.status === 401 &&
        !suppressAuthRedirect &&
        window.location.pathname !== "/login"
      ) {
        window.location.assign("/login");
      }
      return response;
    });
  };

  document.querySelectorAll("[data-auth-form]").forEach(function (form) {
    form.addEventListener("submit", async function (event) {
      event.preventDefault();
      const message = form.querySelector("[data-form-message]");
      message.textContent = "";
      message.classList.add("d-none");
      const formData = new FormData(form);
      const json = {};
      formData.forEach(function (value, key) {
        json[key] = value;
      });

      let response;
      try {
        response = await window.apiFetch(form.dataset.endpoint, {
          method: "POST",
          json: json,
        });
      } catch {
        message.textContent = "Could not reach the server. Please try again.";
        message.classList.remove("d-none");
        return;
      }

      const result = await response.json();
      if (!response.ok) {
        message.textContent = result.error;
        message.classList.remove("d-none");
        return;
      }

      if (form.dataset.authForm === "login") {
        const nextPath = new URLSearchParams(window.location.search).get("next");
        const safeNextPath =
          nextPath &&
          nextPath.startsWith("/") &&
          !nextPath.startsWith("//") &&
          !nextPath.startsWith("/\\")
            ? nextPath
            : "/problems";
        window.location.assign(safeNextPath);
        return;
      }

      message.textContent = result.message;
      message.classList.remove("d-none");
      message.classList.add("alert-success");
      form.reset();
    });
  });

  const logoutButton = document.querySelector("[data-logout]");
  if (logoutButton) {
    logoutButton.addEventListener("click", async function () {
      const message = document.querySelector("[data-nav-message]");
      let response;
      try {
        response = await window.apiFetch("/api/auth/logout", { method: "POST" });
      } catch {
        message.textContent = "Could not reach the server. Please try again.";
        message.classList.remove("d-none", "alert-success");
        message.classList.add("alert-danger");
        return;
      }

      if (!response.ok) {
        const result = await response.json();
        message.textContent = result.error;
        message.classList.remove("d-none", "alert-success");
        message.classList.add("alert-danger");
        return;
      }

      window.location.assign("/");
    });
  }
})();
