(function () {
  const root = document.querySelector("[data-profile]");
  if (!root) {
    return;
  }

  const username = root.querySelector("[data-profile-username]");
  const level = root.querySelector("[data-profile-level]");
  const score = root.querySelector("[data-profile-score]");
  const streak = root.querySelector("[data-profile-streak]");
  const streakBest = root.querySelector("[data-profile-streak-best]");
  const message = root.querySelector("[data-profile-message]");
  const tracksRoot = root.querySelector("[data-profile-tracks]");

  function showError(text) {
    message.textContent = text;
    message.classList.remove("d-none");
  }

  function makeTrackCard(track) {
    const card = document.createElement("section");
    card.className = "sample-card profile-track-card";

    const title = document.createElement("h2");
    title.className = "section-title";
    title.textContent =
      track.difficulty.charAt(0).toUpperCase() + track.difficulty.slice(1);

    const medalLabel = document.createElement("p");
    medalLabel.className = "profile-track-medal";
    if (track.medal === "gold") {
      medalLabel.textContent = "Gold";
    } else if (track.medal === "bronze") {
      medalLabel.textContent = "Bronze";
    } else {
      medalLabel.textContent = "Not yet";
    }

    const counts = document.createElement("p");
    counts.className = "profile-track-counts";
    counts.textContent =
      String(track.solved) + " solved · " + String(track.clean) + " clean";
    card.append(title, medalLabel, counts);
    return card;
  }

  async function loadProfile() {
    try {
      const response = await window.apiFetch("/api/me");
      if (response.status === 401) {
        showError("Please log in to view your profile.");
        return;
      }
      if (!response.ok) {
        showError("Could not load your profile. Please try again.");
        return;
      }

      const profile = await response.json();
      username.textContent = profile.username;
      level.textContent = String(profile.level);
      score.textContent = String(profile.score);
      streak.textContent = String(profile.streak);
      streakBest.textContent = String(profile.streak_best);
      profile.tracks.forEach(function (track) {
        tracksRoot.appendChild(makeTrackCard(track));
      });
    } catch {
      showError("Could not load your profile. Please try again.");
    }
  }

  loadProfile();
})();
