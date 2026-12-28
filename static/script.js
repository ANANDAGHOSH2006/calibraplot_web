const homeView = document.getElementById("home-view");
const reportView = document.getElementById("report-view");
const fileInput = document.getElementById("csv-file-input");
const folderInput = document.getElementById("csv-folder-input");
const fileListEl = document.getElementById("file-list");
const thresholdInput = document.getElementById("threshold-input");
const sendBtn = document.getElementById("send-btn");
const printBtn = document.getElementById("print-btn");
const refreshBtn = document.getElementById("refresh-btn");
const errorMsg = document.getElementById("error-msg");
const loadingEl = document.getElementById("loading");
const reportImage = document.getElementById("report-image");
const metricsTbody = document.querySelector("#metrics-table tbody");

let selectedFiles = [];

function showError(message) {
  errorMsg.textContent = message;
  errorMsg.classList.remove("hidden");
}

function hideError() {
  errorMsg.textContent = "";
  errorMsg.classList.add("hidden");
}

function getCsvFiles() {
  return selectedFiles.filter((f) => f.name.toLowerCase().endsWith(".csv"));
}

function updateFileList() {
  const csvFiles = getCsvFiles();
  if (csvFiles.length === 0) {
    fileListEl.textContent = "No CSV files selected yet.";
    return;
  }
  const names = csvFiles.slice(0, 4).map((f) => f.name).join(", ");
  const extra = csvFiles.length > 4 ? ` and ${csvFiles.length - 4} more` : "";
  fileListEl.textContent = `Selected files (${csvFiles.length}): ${names}${extra}`;
}

fileInput.addEventListener("change", (e) => {
  selectedFiles = Array.from(e.target.files || []);
  hideError();
  updateFileList();
});

folderInput.addEventListener("change", (e) => {
  selectedFiles = Array.from(e.target.files || []);
  hideError();
  updateFileList();
});

sendBtn.addEventListener("click", async () => {
  const csvFiles = getCsvFiles();
  if (csvFiles.length === 0) {
    showError("Please upload at least one CSV file or folder first.");
    return;
  }

  const thresholdValue = Number.parseFloat(thresholdInput.value);
  if (!Number.isFinite(thresholdValue) || thresholdValue <= 0) {
    showError("Threshold must be a valid number greater than 0.");
    return;
  }

  hideError();
  loadingEl.classList.remove("hidden");
  sendBtn.disabled = true;

  const formData = new FormData();
  csvFiles.forEach((file) => formData.append("files", file));
  formData.append("threshold", String(thresholdValue));

  try {
    const res = await fetch("/api/analyze", { method: "POST", body: formData });
    const data = await res.json();

    if (!res.ok) {
      throw new Error(data.error || "An error occurred while analyzing the files.");
    }

    reportImage.src = data.image;
    metricsTbody.innerHTML = "";

    Object.entries(data.metrics).forEach(([runId, m]) => {
      const passed = m.mae <= data.threshold;
      const tr = document.createElement("tr");

      // Build cells safely with textContent to prevent XSS
      const runCell = document.createElement("td");
      const strong = document.createElement("strong");
      strong.textContent = runId;
      runCell.appendChild(strong);

      const maeCell = document.createElement("td");
      maeCell.textContent = String(m.mae);

      const rmseCell = document.createElement("td");
      rmseCell.textContent = String(m.rmse);

      const p90Cell = document.createElement("td");
      p90Cell.textContent = String(m.p90);

      const maxErrCell = document.createElement("td");
      maxErrCell.textContent = `${m.max_error > 0 ? "+" : ""}${m.max_error}`;

      const statusCell = document.createElement("td");
      statusCell.className = passed ? "badge-pass" : "badge-fail";
      statusCell.textContent = passed ? "PASS" : "HIGH ERROR";

      tr.append(runCell, maeCell, rmseCell, p90Cell, maxErrCell, statusCell);
      metricsTbody.appendChild(tr);
    });

    homeView.classList.add("hidden");
    reportView.classList.remove("hidden");
  } catch (err) {
    showError(err instanceof Error ? err.message : "Failed to connect to the server.");
  } finally {
    loadingEl.classList.add("hidden");
    sendBtn.disabled = false;
  }
});

printBtn.addEventListener("click", () => {
  window.print();
});

refreshBtn.addEventListener("click", () => {
  selectedFiles = [];
  fileInput.value = "";
  folderInput.value = "";
  updateFileList();
  hideError();
  reportView.classList.add("hidden");
  homeView.classList.remove("hidden");
});