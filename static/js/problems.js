(function () {
  const listRoot = document.querySelector("[data-problem-list]");
  if (listRoot) {
    initializeProblemList(listRoot);
    initializeLevelProgress(listRoot);
  }

  const detailRoot = document.querySelector("[data-problem-detail]");
  if (detailRoot) {
    initializeProblemDetail(detailRoot);
  }

  async function initializeLevelProgress(root) {
    const card = root.querySelector("[data-level-progress]");
    if (!card) {
      return;
    }

    const levelTitle = card.querySelector("[data-current-level]");
    const currentTrackLine = card.querySelector("[data-current-track]");
    const lockedTracks = card.querySelector("[data-locked-tracks]");

    try {
      const response = await window.apiFetch("/api/me");
      if (response.status === 401) {
        return;
      }
      if (!response.ok) {
        throw new Error("Could not load level progress.");
      }

      const profile = await response.json();
      levelTitle.textContent = "Level " + String(profile.level);
      const currentTrack = profile.tracks[profile.level - 1];
      if (currentTrack) {
        const difficulty = currentTrack.difficulty;
        const label = difficulty.charAt(0).toUpperCase() + difficulty.slice(1);
        currentTrackLine.textContent =
          label + ": " + String(currentTrack.clean) + "/" +
          String(currentTrack.gold_clean) + " clean (Gold) or " +
          String(currentTrack.solved) + "/" +
          String(currentTrack.bronze_total) + " solved (Bronze)";
      }

      profile.tracks.forEach(function (track, index) {
        if (track.unlocked) {
          return;
        }
        const lock = document.createElement("p");
        lock.className = "level-progress-lock";
        const label = track.difficulty.charAt(0).toUpperCase() +
          track.difficulty.slice(1);
        lock.textContent = "🔒 " + label + ": Reach Level " + String(index + 1);
        lockedTracks.appendChild(lock);
      });
    } catch {
      levelTitle.textContent = "Level progress unavailable";
    }
  }

  function initializeProblemList(root) {
    const cards = root.querySelector("[data-problem-cards]");
    const search = root.querySelector("[data-search]");
    const message = root.querySelector("[data-list-message]");
    const count = root.querySelector("[data-problem-count]");
    const loadMore = root.querySelector("[data-load-more]");
    const state = { difficulty: "", tag: "", query: "", page: 1, hasMore: false, loading: false };
    let searchTimer;

    function showMessage(text) {
      message.textContent = text;
      message.classList.toggle("d-none", !text);
    }

    function makeProblemCard(problem) {
      const card = document.createElement(problem.locked ? "div" : "a");
      card.className = problem.locked ? "problem-card is-locked" : "problem-card";
      if (problem.locked) {
        card.setAttribute("aria-disabled", "true");
      } else {
        card.href = "/problems/" + encodeURIComponent(problem.slug);
      }

      const copy = document.createElement("span");
      copy.className = "problem-card-copy";
      const title = document.createElement("span");
      title.className = "problem-card-title";
      title.textContent = problem.title;
      const tags = document.createElement("span");
      tags.className = "problem-card-tags";
      tags.textContent = problem.tags.join(" · ");
      copy.append(title, tags);

      const badge = document.createElement("span");
      badge.className = "difficulty-badge difficulty-" + problem.difficulty;
      badge.textContent = problem.difficulty.charAt(0).toUpperCase() + problem.difficulty.slice(1);
      card.append(copy, badge);
      if (problem.locked) {
        const lock = document.createElement("span");
        lock.className = "problem-card-lock";
        lock.textContent = "🔒 Locked";
        card.appendChild(lock);
      }
      return card;
    }

    async function loadProblems(reset) {
      if (state.loading) {
        return;
      }
      state.loading = true;
      loadMore.disabled = true;
      showMessage("");
      if (reset) {
        state.page = 1;
        cards.replaceChildren();
        count.textContent = "Loading…";
      }

      const params = new URLSearchParams();
      params.set("page", String(state.page));
      params.set("limit", "10");
      if (state.difficulty) params.set("difficulty", state.difficulty);
      if (state.tag) params.set("tag", state.tag);
      if (state.query) params.set("q", state.query);

      try {
        const response = await window.apiFetch("/api/problems?" + params.toString());
        if (response.status === 401) {
          window.location.assign("/login");
          return;
        }
        const result = await response.json();
        if (!response.ok) {
          throw new Error(result.error || "Could not load problems.");
        }
        result.problems.forEach(function (problem) {
          cards.appendChild(makeProblemCard(problem));
        });
        state.hasMore = result.has_more;
        count.textContent = result.problems.length === 0 && state.page === 1
          ? "No problems"
          : cards.childElementCount + (state.hasMore ? "+" : "") + " problems";
        loadMore.classList.toggle("d-none", !state.hasMore);
        if (result.problems.length === 0 && state.page === 1) {
          showMessage("No problems match those filters.");
        }
      } catch (error) {
        showMessage(error.message || "Could not load problems.");
      } finally {
        state.loading = false;
        loadMore.disabled = false;
      }
    }

    root.querySelectorAll("[data-difficulty]").forEach(function (button) {
      button.addEventListener("click", function () {
        state.difficulty = button.dataset.difficulty;
        root.querySelectorAll("[data-difficulty]").forEach(function (chip) {
          chip.classList.toggle("is-selected", chip === button);
        });
        loadProblems(true);
      });
    });

    root.querySelectorAll("[data-tag]").forEach(function (button) {
      button.addEventListener("click", function () {
        state.tag = state.tag === button.dataset.tag ? "" : button.dataset.tag;
        root.querySelectorAll("[data-tag]").forEach(function (chip) {
          chip.classList.toggle("is-selected", chip.dataset.tag === state.tag);
        });
        loadProblems(true);
      });
    });

    search.addEventListener("input", function () {
      window.clearTimeout(searchTimer);
      searchTimer = window.setTimeout(function () {
        state.query = search.value.trim();
        loadProblems(true);
      }, 250);
    });

    loadMore.addEventListener("click", function () {
      if (state.hasMore) {
        state.page += 1;
        loadProblems(false);
      }
    });
    loadProblems(true);
  }

  function initializeProblemDetail(root) {
    const tabs = root.querySelectorAll("[data-tab]");
    const panels = root.querySelectorAll("[data-panel]");

    tabs.forEach(function (tab) {
      tab.addEventListener("click", function () {
        tabs.forEach(function (item) {
          const selected = item === tab;
          item.classList.toggle("is-active", selected);
          item.setAttribute("aria-selected", String(selected));
        });
        panels.forEach(function (panel) {
          const selected = panel.dataset.panel === tab.dataset.tab;
          panel.hidden = !selected;
          panel.classList.toggle("d-none", !selected);
        });
      });
    });

    const editor = root.querySelector("[data-code-editor]");
    if (!editor) {
      return;
    }

    editor.addEventListener("keydown", function (event) {
      if (event.key === "Tab") {
        event.preventDefault();
        insertAtCursor(editor, "    ");
      }
    });

    root.querySelectorAll("[data-symbol]").forEach(function (button) {
      button.addEventListener("click", function () {
        const symbol = button.dataset.symbol === "Tab" ? "    " : button.dataset.symbol;
        editor.focus();
        insertAtCursor(editor, symbol);
      });
    });
  }

  function insertAtCursor(editor, text) {
    const start = editor.selectionStart;
    const end = editor.selectionEnd;
    editor.setRangeText(text, start, end, "end");
    editor.dispatchEvent(new Event("input", { bubbles: true }));
  }
})();
