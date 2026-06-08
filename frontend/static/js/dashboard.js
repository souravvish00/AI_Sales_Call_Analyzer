(function () {
  const tableBody = document.querySelector("#calls-table tbody");
  const refreshBtn = document.getElementById("refresh-btn");
  const statusBox = document.getElementById("status");

  async function loadCalls() {
    SCA.showMessage(statusBox, "info", "Loading calls...");
    try {
      const data = await SCA.api("/api/calls");
      tableBody.innerHTML = "";
      if (!data.calls || data.calls.length === 0) {
        tableBody.appendChild(SCA.el("tr", {}, SCA.el("td", { colspan: "5", class: "muted", text: "No calls yet. Upload one to get started." })));
      } else {
        for (const call of data.calls) {
          const actions = SCA.el("div", { class: "row" });
          actions.appendChild(SCA.el("button", { class: "btn secondary", onclick: () => analyse(call.call_id), text: "Analyse" }));
          actions.appendChild(SCA.el("button", { class: "btn secondary", onclick: () => generateReport(call.call_id), text: "Report" }));
          actions.appendChild(SCA.el("a", { class: "btn", href: /report/, text: "Open" }));

          const row = SCA.el("tr", {}, [
            SCA.el("td", {}, SCA.el("code", { text: call.call_id })),
            SCA.el("td", { text: call.filename }),
            SCA.el("td", {}, SCA.statusPill(call.status)),
            SCA.el("td", { text: call.duration_seconds ? call.duration_seconds.toFixed(1) + "s" : "—" }),
            SCA.el("td", {}, actions),
          ]);
          tableBody.appendChild(row);
        }
      }
      SCA.showMessage(statusBox, "success", Loaded  call(s).);
    } catch (err) {
      SCA.showMessage(statusBox, "error", err.message || "Failed to load calls");
    }
  }

  async function analyse(callId) {
    SCA.showMessage(statusBox, "info", Queued analysis for ...);
    try {
      await SCA.api(/analyze/, { method: "POST" });
      SCA.showMessage(statusBox, "success", "Analysis is running. Refresh in a moment to see the status.");
    } catch (err) {
      SCA.showMessage(statusBox, "error", err.message);
    }
  }

  async function generateReport(callId) {
    SCA.showMessage(statusBox, "info", Generating report for ...);
    try {
      await SCA.api(/reports/, { method: "POST" });
      SCA.showMessage(statusBox, "success", "Report ready. Open the call to download it.");
    } catch (err) {
      SCA.showMessage(statusBox, "error", err.message);
    }
  }

  if (refreshBtn) refreshBtn.addEventListener("click", loadCalls);
  loadCalls();
  setInterval(loadCalls, 15000);
})();
