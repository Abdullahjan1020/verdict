(function () {
  const root = document.querySelector("[data-leaderboard]");
  if (!root) {
    return;
  }

  const entriesRoot = root.querySelector("[data-leaderboard-entries]");
  const message = root.querySelector("[data-leaderboard-message]");
  const myRank = root.querySelector("[data-my-rank]");
  const myScore = root.querySelector("[data-my-score]");
  const loadMore = root.querySelector("[data-leaderboard-more]");
  const state = { page: 1, hasMore: false, loading: false, username: "" };

  function showMessage(text) {
    message.textContent = text;
    message.classList.toggle("d-none", !text);
  }

  function makeCell(value, className) {
    const cell = document.createElement("td");
    if (className) {
      cell.className = className;
    }
    cell.textContent = value;
    return cell;
  }

  function addEntry(entry) {
    const row = document.createElement("tr");
    if (entry.username === state.username) {
      row.className = "is-current-user";
    }
    row.append(
      makeCell("#" + entry.rank, "leaderboard-rank-column"),
      makeCell(entry.username, "leaderboard-name"),
      makeCell(String(entry.score), "leaderboard-score-column"),
      makeCell(String(entry.level), "leaderboard-level-column")
    );
    entriesRoot.appendChild(row);
  }

  async function loadPage(reset) {
    if (state.loading) {
      return;
    }
    state.loading = true;
    loadMore.disabled = true;
    showMessage("");
    if (reset) {
      state.page = 1;
      entriesRoot.replaceChildren();
      myRank.textContent = "Loading…";
      myScore.textContent = "";
    }

    try {
      const response = await window.apiFetch(
        "/api/leaderboard?page=" + state.page + "&limit=20",
        { suppressAuthRedirect: true }
      );
      if (response.status === 401) {
        myRank.textContent = "Could not load your rank.";
        showMessage("Please log in to view the leaderboard.");
        return;
      }
      if (!response.ok) {
        myRank.textContent = "Could not load your rank.";
        showMessage("Could not load the leaderboard. Please try again.");
        return;
      }

      const result = await response.json();
      state.username = result.me.username;
      if (result.me.rank === null) {
        myRank.textContent = "Not ranked yet";
      } else {
        myRank.textContent = "#" + result.me.rank;
      }
      myScore.textContent = String(result.me.score) + " points";
      result.entries.forEach(addEntry);
      state.hasMore = result.has_more;
      loadMore.classList.toggle("d-none", !state.hasMore);
      if (entriesRoot.childElementCount === 0 && state.page === 1) {
        showMessage("No leaderboard entries yet.");
      }
    } catch {
      myRank.textContent = "Could not load your rank.";
      showMessage("Could not load the leaderboard. Please try again.");
    } finally {
      state.loading = false;
      loadMore.disabled = false;
    }
  }

  loadMore.addEventListener("click", function () {
    if (state.hasMore && !state.loading) {
      state.page += 1;
      loadPage(false);
    }
  });

  loadPage(true);
})();
