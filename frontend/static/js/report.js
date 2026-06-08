(function () {
  const statusBox = document.getElementById("status");
  const analyseBtn = document.getElementById("analyse-btn");
  const reportBtn = document.getElementById("report-btn");
  const downloadLink = document.getElementById("download-link");
  const summary = document.getElementById("summary");
  const transcript = document.getElementById("transcript");
  const sentimentLabel = document.getElementById("sentiment-label");
  const sentimentScore = document.getElementById("sentiment-score");
  const interest = document.getElementById("interest");
  const nextAction = document.getElementById("next-action");
  const objections = document.getElementById("objections");
  const keywords = document.getElementById("keywords");
  const statusPill = document.getElementById("status-pill");

  const callId = document.body.dataset.callId;

  function renderAnalysis(data) {
    summary.textContent = data.summary || "Not yet available.";
    transcript.textContent = data.transcript || "Not yet available.";
    sentimentLabel.textContent = data.sentiment_label || "—";
    sentimentScore.textContent = data.sentiment_score != null ? data.sentiment_score.toFixed(2) : "—";
    interest.textContent = data.interest_level || "—";
    nextAction.textContent = data.next_action || "Not specified";
    objections.textContent = (data.objections || []).join(", ") || "None detected";
    keywords.textContent = (data.keywords || []).join(", ") || "None detected";
  }

  async function refresh() {
    try {
      const data = await SCA.api(`/analyze/${callId}`);
      renderAnalysis(data);
      statusPill.className = "pill completed";
      statusPill.textContent = "completed";
    } catch (err) {
      statusPill.className = "pill failed";
      statusPill.textContent = "not ready";
      SCA.showMessage(statusBox, "info", "Analysis not ready. Click 'Run analysis' to start the pipeline.");
    }
  }

  async function runAnalysis() {
    analyseBtn.disabled = true;
    SCA.showMessage(statusBox, "info", "Starting analysis pipeline...");
    try {
      await SCA.api(`/analyze/${callId}`, { method: "POST" });
      SCA.showMessage(statusBox, "success", "Pipeline is running. Polling for results...");
      const started = Date.now();
      const interval = setInterval(async () => {
        if (Date.now() - started > 5 * 60 * 1000) {
          clearInterval(interval);
          SCA.showMessage(statusBox, "error", "Timed out waiting for analysis.");
          analyseBtn.disabled = false;
          return;
        }
        try {
          await refresh();
          clearInterval(interval);
          analyseBtn.disabled = false;
          SCA.showMessage(statusBox, "success", "Analysis complete.");
        } catch (_) {
          // keep polling
        }
      }, 4000);
    } catch (err) {
      SCA.showMessage(statusBox, "error", err.message);
      analyseBtn.disabled = false;
    }
  }

  async function buildReport() {
    reportBtn.disabled = true;
    SCA.showMessage(statusBox, "info", "Generating PDF report...");
    try {
      const data = await SCA.api(`/reports/${callId}`, { method: "POST" });
      downloadLink.href = `/reports/${callId}/download`;
      downloadLink.style.display = "inline-flex";
      SCA.showMessage(statusBox, "success", `Report ready (${data.format}).`);
    } catch (err) {
      SCA.showMessage(statusBox, "error", err.message);
    } finally {
      reportBtn.disabled = false;
    }
  }

  if (analyseBtn) analyseBtn.addEventListener("click", runAnalysis);
  if (reportBtn) reportBtn.addEventListener("click", buildReport);

  refresh();
})();
