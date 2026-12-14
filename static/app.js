// Small client-side enhancements. The app works without JavaScript:
// the server handles all saving, validation and filtering by status.

document.addEventListener("DOMContentLoaded", () => {
  // 1. Live search: hide table rows that do not match what the user types.
  const search = document.getElementById("search");
  const rows = document.querySelectorAll("#applications-table tbody tr");
  const counter = document.getElementById("result-count");
  const noMatches = document.getElementById("no-matches");

  if (search && rows.length) {
    const update = () => {
      const term = search.value.trim().toLowerCase();
      let visible = 0;
      rows.forEach((row) => {
        const match = row.dataset.search.includes(term);
        row.hidden = !match;
        if (match) visible += 1;
      });
      counter.textContent = term ? `${visible} of ${rows.length} shown` : "";
      noMatches.hidden = visible !== 0;
    };
    search.addEventListener("input", update);
  }

  // 2. Ask for confirmation before deleting.
  document.querySelectorAll("form[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      if (!window.confirm(form.dataset.confirm)) {
        event.preventDefault();
      }
    });
  });

  // 3. Date helper: the follow-up date cannot be earlier than the applied date.
  const applied = document.getElementById("applied_on");
  const followUp = document.getElementById("follow_up_on");
  if (applied && followUp) {
    const sync = () => {
      followUp.min = applied.value || "";
    };
    applied.addEventListener("change", sync);
    sync();
  }
});
