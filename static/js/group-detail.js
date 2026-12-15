(function () {
  const root = document.querySelector("[data-group-detail]");
  if (!root) {
    return;
  }

  const groupId = root.dataset.groupId;
  const entries = root.querySelector("[data-group-entries]");
  const message = root.querySelector("[data-group-message]");
  const actionMessage = root.querySelector("[data-action-message]");
  const codeInput = root.querySelector("[data-invite-code]");
  const copyButton = root.querySelector("[data-copy-code]");
  const copyMessage = root.querySelector("[data-copy-message]");

  function showMessage(element, text) {
    element.textContent = text;
    element.classList.toggle("d-none", !text);
  }

  function makeLeaderboardRow(entry) {
    const row = document.createElement("tr");
    if (entry.is_me) {
      row.classList.add("is-current-user");
    }

    const rank = document.createElement("td");
    rank.className = "leaderboard-rank-column";
    rank.textContent = "#" + String(entry.rank);

    const username = document.createElement("td");
    username.className = "leaderboard-name";
    username.textContent = entry.username;

    const score = document.createElement("td");
    score.className = "leaderboard-score-column";
    score.textContent = String(entry.score);

    row.append(rank, username, score);
    return row;
  }

  async function loadLeaderboard() {
    try {
      const response = await window.apiFetch(
        "/api/groups/" + encodeURIComponent(groupId) + "/leaderboard"
      );
      const result = await response.json();
      if (!response.ok) {
        showMessage(message, result.error || "Could not load this leaderboard.");
        return;
      }
      result.entries.forEach(function (entry) {
        entries.appendChild(makeLeaderboardRow(entry));
      });
    } catch {
      showMessage(message, "Could not load this leaderboard. Please try again.");
    }
  }

  function fallbackCopy() {
    codeInput.focus();
    codeInput.select();
    return document.execCommand("copy");
  }

  async function copyInviteCode() {
    try {
      if (navigator.clipboard && window.isSecureContext) {
        try {
          await navigator.clipboard.writeText(codeInput.value);
        } catch {
          if (!fallbackCopy()) {
            throw new Error("Copy command failed.");
          }
        }
      } else if (!fallbackCopy()) {
        throw new Error("Copy command failed.");
      }
      copyButton.textContent = "Copied";
      window.setTimeout(function () {
        copyButton.textContent = "Copy";
      }, 2000);
    } catch {
      showMessage(copyMessage, "Could not copy. Select the code and copy it.");
    }
  }

  async function submitGroupAction(button, endpoint, method, confirmText) {
    if (!window.confirm(confirmText)) {
      return;
    }
    button.disabled = true;
    showMessage(actionMessage, "");
    try {
      const response = await window.apiFetch(endpoint, { method: method });
      const result = await response.json();
      if (!response.ok) {
        showMessage(actionMessage, result.error || "Could not update the group.");
        return;
      }
      window.location.assign("/groups");
    } catch {
      showMessage(actionMessage, "Could not reach the server. Please try again.");
    } finally {
      button.disabled = false;
    }
  }

  copyButton.addEventListener("click", copyInviteCode);
  const deleteButton = root.querySelector("[data-delete-group]");
  if (deleteButton) {
    deleteButton.addEventListener("click", function () {
      submitGroupAction(
        deleteButton,
        "/api/groups/" + encodeURIComponent(groupId),
        "DELETE",
        "Delete this group?"
      );
    });
  }

  const leaveButton = root.querySelector("[data-leave-group]");
  if (leaveButton) {
    leaveButton.addEventListener("click", function () {
      submitGroupAction(
        leaveButton,
        "/api/groups/" + encodeURIComponent(groupId) + "/leave",
        "POST",
        "Leave this group?"
      );
    });
  }

  loadLeaderboard();
})();
