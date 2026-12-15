(function () {
  const root = document.querySelector("[data-groups]");
  if (!root) {
    return;
  }

  const list = root.querySelector("[data-groups-list]");
  const listMessage = root.querySelector("[data-groups-message]");

  function showMessage(element, text) {
    element.textContent = text;
    element.classList.toggle("d-none", !text);
  }

  function makeGroupCard(group) {
    const card = document.createElement("article");
    card.className = "sample-card group-card";

    const copy = document.createElement("div");
    copy.className = "group-card-copy";
    const name = document.createElement("h3");
    name.className = "group-card-name";
    name.textContent = group.name;
    const count = document.createElement("p");
    count.className = "group-card-count";
    count.textContent = String(group.member_count) + " members";
    copy.append(name, count);

    const actions = document.createElement("div");
    actions.className = "group-card-actions";
    if (group.is_owner) {
      const badge = document.createElement("span");
      badge.className = "badge text-bg-primary";
      badge.textContent = "Owner";
      actions.appendChild(badge);
    }
    const link = document.createElement("a");
    link.className = "btn btn-outline-primary touch-target";
    link.href = "/groups/" + encodeURIComponent(group.id);
    link.textContent = "Open";
    actions.appendChild(link);

    card.append(copy, actions);
    return card;
  }

  async function loadGroups() {
    try {
      const response = await window.apiFetch("/api/groups");
      const result = await response.json();
      if (!response.ok) {
        showMessage(listMessage, result.error || "Could not load your groups.");
        return;
      }

      list.replaceChildren();
      if (result.length === 0) {
        showMessage(listMessage, "You are not in any group yet.");
        return;
      }
      showMessage(listMessage, "");
      result.forEach(function (group) {
        list.appendChild(makeGroupCard(group));
      });
    } catch {
      showMessage(listMessage, "Could not load your groups. Please try again.");
    }
  }

  async function submitGroupForm(form, endpoint, fieldName, errorSelector, buttonText) {
    const button = form.querySelector("button[type='submit']");
    const error = root.querySelector(errorSelector);
    const input = form.elements[fieldName];
    showMessage(error, "");
    button.disabled = true;

    try {
      const response = await window.apiFetch(endpoint, {
        method: "POST",
        json: { [fieldName]: input.value },
      });
      const result = await response.json();
      if (!response.ok) {
        showMessage(error, result.error || buttonText);
        return;
      }
      window.location.assign("/groups/" + encodeURIComponent(result.id));
    } catch {
      showMessage(error, "Could not reach the server. Please try again.");
    } finally {
      button.disabled = false;
    }
  }

  root.querySelector("[data-create-group]").addEventListener("submit", function (event) {
    event.preventDefault();
    submitGroupForm(
      event.currentTarget,
      "/api/groups",
      "name",
      "[data-create-error]",
      "Could not create the group."
    );
  });

  root.querySelector("[data-join-group]").addEventListener("submit", function (event) {
    event.preventDefault();
    submitGroupForm(
      event.currentTarget,
      "/api/groups/join",
      "invite_code",
      "[data-join-error]",
      "Could not join the group."
    );
  });

  loadGroups();
})();
