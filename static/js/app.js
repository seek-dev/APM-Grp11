const $ = (id) => document.getElementById(id);
let session = null;
let copies = 1;
let paperSize = "A4";
let printColor = "Black and White";
let paymentTimer = null;

function showStep(name) {
  document.querySelectorAll(".panel").forEach(p => p.classList.remove("active"));
  $(name).classList.add("active");
  const labels = { stepCode:"Step 1 of 3", stepConfigure:"Step 2 of 3", stepPayment:"Payment", stepPrinting:"Printing" };
  $("stepIndicator").textContent = labels[name];
}

function money(value) { return `₱${Number(value || 0).toFixed(2)}`; }
function toast(message) {
  $("toast").textContent = message;
  $("toast").classList.add("show");
  setTimeout(() => $("toast").classList.remove("show"), 2600);
}

$("pdfInput").addEventListener("change", (event) => {
  const file = event.target.files[0];
  if (!file) return;
  $("entryMessage").textContent = "";
  $("uploadProgressWrap").classList.remove("hidden");
  $("uploadProgress").style.width = "0%";
  $("uploadProgressLabel").textContent = "Uploading PDF…";

  const form = new FormData();
  form.append("file", file);
  const request = new XMLHttpRequest();
  request.open("POST", "/api/upload");
  request.upload.addEventListener("progress", (progressEvent) => {
    if (!progressEvent.lengthComputable) return;
    const percent = Math.round(progressEvent.loaded / progressEvent.total * 100);
    $("uploadProgress").style.width = `${percent}%`;
    $("uploadProgressLabel").textContent = `Uploading PDF… ${percent}%`;
  });
  request.onload = () => {
    let data = {};
    try { data = JSON.parse(request.responseText); } catch (_) {}
    if (request.status >= 200 && request.status < 300) {
      $("uploadProgress").style.width = "100%";
      $("uploadProgressLabel").textContent = "Upload complete";
      session = data;
      setTimeout(() => openConfigure(data), 250);
    } else {
      $("uploadProgressWrap").classList.add("hidden");
      $("entryMessage").textContent = data.error || "Upload failed.";
    }
  };
  request.onerror = () => {
    $("uploadProgressWrap").classList.add("hidden");
    $("entryMessage").textContent = "Unable to upload the PDF.";
  };
  request.send(form);
  event.target.value = "";
});

async function continueByCode() {
  const code = $("codeInput").value.replace(/\D/g, "");
  if (code.length !== 6) { $("entryMessage").textContent = "Enter a valid six-digit code."; return; }
  try {
    const response = await fetch(`/api/code/${code}`);
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Code not found.");
    session = data; openConfigure(data);
  } catch (error) { $("entryMessage").textContent = error.message; }
}
$("codeButton").addEventListener("click", continueByCode);
$("codeInput").addEventListener("keydown", e => { if (e.key === "Enter") continueByCode(); });

function openConfigure(data) {
  copies = data.copies || 1; paperSize = data.paper_size || "A4";
  printColor = data.color || "Black and White";
  $("configFilename").textContent = data.filename;
  $("configPages").textContent = data.pages;
  $("copiesValue").textContent = copies;
  $("estimatedCost").textContent = money(data.pages * copies * (printColor === "Colored" ? 2 : 1));
  document.querySelectorAll(".size-options button").forEach(button => button.classList.toggle("selected", button.dataset.size === paperSize));
  document.querySelectorAll(".color-options button").forEach(button => button.classList.toggle("selected", button.dataset.color === printColor));
  showStep("stepConfigure");
}

function updateEstimate() {
  $("copiesValue").textContent = copies;
  $("estimatedCost").textContent = money(session.pages * copies * (printColor === "Colored" ? 2 : 1));
}
$("copiesMinus").addEventListener("click", () => { copies = Math.max(1, copies - 1); updateEstimate(); });
$("copiesPlus").addEventListener("click", () => { copies = Math.min(99, copies + 1); updateEstimate(); });
document.querySelectorAll(".size-options button").forEach(button => button.addEventListener("click", () => {
  paperSize = button.dataset.size;
  document.querySelectorAll(".size-options button").forEach(b => b.classList.toggle("selected", b === button));
}));
document.querySelectorAll(".color-options button").forEach(button => button.addEventListener("click", () => {
  printColor = button.dataset.color;
  document.querySelectorAll(".color-options button").forEach(b => b.classList.toggle("selected", b === button));
  updateEstimate();
}));

$("configureButton").addEventListener("click", async () => {
  try {
    const response = await fetch(`/api/session/${session.session_id || session.id}/configure`, {
      method:"POST", headers:{"Content-Type":"application/json"},
      body:JSON.stringify({copies, paper_size:paperSize, color:printColor})
    });
    const data = await response.json(); if (!response.ok) throw new Error(data.error);
    session = data; openPayment(data);
  } catch (error) { toast(error.message); }
});

function openPayment(data) {
  $("sumFilename").textContent = data.filename;
  $("sumPages").textContent = data.pages * data.copies;
  $("sumCopies").textContent = data.copies;
  $("sumSize").textContent = data.paper_size;
  $("sumColor").textContent = data.color;
  showStep("stepPayment"); refreshPayment();
  clearInterval(paymentTimer);
  paymentTimer = setInterval(refreshPayment, 1000);
}

async function refreshPayment() {
  if (!session) return;
  try {
    const response = await fetch(`/api/session/${session.id || session.session_id}`);
    const data = await response.json(); if (!response.ok) return;
    $("totalCost").textContent = money(data.cost);
    $("insertedAmount").textContent = money(data.inserted);
    $("remainingAmount").textContent = money(data.remaining);
    $("paymentProgress").style.width = `${Math.min(100, data.cost ? data.inserted / data.cost * 100 : 0)}%`;
    const ready = data.payment_status === "READY TO PRINT";
    const button = $("printButton"); button.disabled = !ready;
    button.textContent = ready ? "PRINT" : "STILL PAYING";
    button.className = ready ? "primary" : "pay-status";
  } catch (_) {}
}

$("printButton").addEventListener("click", async () => {
  if ($("printButton").disabled) return;
  clearInterval(paymentTimer);
  showStep("stepPrinting");
  try {
    const id = session.id || session.session_id;
    const response = await fetch(`/api/session/${id}/print`, {method:"POST"});
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Unable to start printing.");
    $("printFilename").textContent = session.filename;
    pollProgress(id);
  } catch (error) {
    $("printEyebrow").textContent = "Print error";
    $("printTitle").textContent = error.message;
  }
});

async function pollProgress(id) {
  const timer = setInterval(async () => {
    try {
      const response = await fetch(`/api/session/${id}/progress`);
      const data = await response.json();
      $("printProgress").style.width = `${data.progress}%`;
      $("printProgressLabel").textContent = data.status === "completed" ? "Printing completed" : data.status === "failed" ? "Printing failed" : `Printing in progress · ${data.copies} copy/copies`;
      if (data.status === "completed" || data.status === "failed") {
        clearInterval(timer);
        $("printEyebrow").textContent = data.status === "completed" ? "Completed" : "Printer error";
        $("printTitle").textContent = data.status === "completed" ? "Printing completed successfully." : "The printer could not complete the job.";
        $("doneButton").classList.remove("hidden");
      }
    } catch (_) {}
  }, 1000);
}

$("doneButton").addEventListener("click", () => location.reload());
document.querySelectorAll("[data-back]").forEach(button => button.addEventListener("click", () => showStep(button.dataset.back === "code" ? "stepCode" : "stepConfigure")));
