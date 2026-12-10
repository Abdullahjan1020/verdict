(function () {
  const root = document.querySelector("[data-problem-detail]");
  if (!root) {
    return;
  }

  const editor = root.querySelector("[data-code-editor]");
  const results = root.querySelector("[data-results-content]");
  const runButton = root.querySelector("[data-run-button]");
  const submitButton = root.querySelector("[data-submit-button]");

  function setButtonsDisabled(disabled) {
    runButton.disabled = disabled;
    submitButton.disabled = disabled;
  }

  function showMessage(text) {
    const message = document.createElement("div");
    message.className = "judge-message";
    message.setAttribute("role", "status");
    message.textContent = text;
    results.replaceChildren(message);
  }

  function showError(status, body) {
    if (status === 429) {
      showMessage("Please wait " + body.retry_after + " seconds");
    } else if (status === 400 && body.error) {
      showMessage(body.error);
    } else if (status === 403) {
      showMessage(body.error || "This problem is locked");
    } else {
      showMessage("Something went wrong");
    }
    setButtonsDisabled(false);
  }

  function showResult(result, mode) {
    const card = document.createElement("div");
    card.className = "verdict-card";

    const badge = document.createElement("div");
    badge.className = "verdict-badge";
    if (result.verdict === "Accepted") {
      badge.classList.add("verdict-badge-success");
    } else if (result.verdict === "Internal Error") {
      badge.classList.add("verdict-badge-warning");
    } else {
      badge.classList.add("verdict-badge-danger");
    }
    badge.textContent = result.verdict;
    card.appendChild(badge);

    if (result.verdict === "Internal Error") {
      const errorText = document.createElement("p");
      errorText.className = "judge-message";
      errorText.textContent = "Judge error, please try again";
      card.appendChild(errorText);
    }

    const details = document.createElement("div");
    details.className = "verdict-details";
    const label = mode === "run" ? "Sample tests" : "All tests";
    const passed = result.passed === null ? 0 : result.passed;
    const total = result.total === null ? 0 : result.total;
    const tests = document.createElement("strong");
    tests.textContent = label + ": " + passed + "/" + total + " tests";
    const time = document.createElement("span");
    time.textContent = "Time: " + result.time_ms + " ms";
    details.append(tests, time);
    card.appendChild(details);

    if (mode === "submit" && result.rewards) {
      const rewards = result.rewards;
      if (rewards.points > 0) {
        appendRewardMessage(card, "+" + String(rewards.points) + " points");
      }
      if (rewards.medal) {
        const medal = String(rewards.medal);
        appendRewardMessage(
          card,
          "Medal earned: " + medal.charAt(0).toUpperCase() + medal.slice(1)
        );
      }
      if (rewards.level_unlocked) {
        appendRewardMessage(
          card,
          "Level unlocked: Level " + String(rewards.level_unlocked)
        );
      }
      if (rewards.streak_current > 0) {
        const days = Number(rewards.streak_current);
        appendRewardMessage(
          card,
          "Streak: " + String(days) + (days === 1 ? " day" : " days")
        );
      }
    }

    results.replaceChildren(card);
  }

  function appendRewardMessage(card, text) {
    const message = document.createElement("p");
    message.className = "reward-message";
    message.textContent = text;
    card.appendChild(message);
  }

  function pollSubmission(submissionId, mode, pollCount) {
    if (pollCount >= 30) {
      showMessage("Taking too long, please try again");
      setButtonsDisabled(false);
      return;
    }

    window.setTimeout(async function () {
      try {
        const response = await window.apiFetch(
          "/api/submissions/" + encodeURIComponent(submissionId)
        );
        if (response.status === 401) {
          setButtonsDisabled(false);
          return;
        }
        if (!response.ok) {
          throw new Error("Could not check submission status.");
        }

        const result = await response.json();
        if (result.status === "done") {
          showResult(result, mode);
          setButtonsDisabled(false);
          return;
        }
        pollSubmission(submissionId, mode, pollCount + 1);
      } catch {
        showMessage("Something went wrong");
        setButtonsDisabled(false);
      }
    }, 2000);
  }

  async function startJudge(mode) {
    setButtonsDisabled(true);
    showMessage("Judging...");
    root.querySelector('[data-tab="results"]').click();

    try {
      const response = await window.apiFetch(
        "/api/problems/" + encodeURIComponent(root.dataset.problemSlug) + "/" + mode,
        {
          method: "POST",
          json: { code: editor.value, language: "python" },
        }
      );
      if (response.status === 401) {
        setButtonsDisabled(false);
        return;
      }
      if (!response.ok) {
        const body = await response.json();
        showError(response.status, body);
        return;
      }

      const submission = await response.json();
      if (!submission.submission_id) {
        showError(500, {});
        return;
      }
      pollSubmission(submission.submission_id, mode, 0);
    } catch {
      showError(500, {});
    }
  }

  runButton.addEventListener("click", function () {
    startJudge("run");
  });
  submitButton.addEventListener("click", function () {
    startJudge("submit");
  });
})();
