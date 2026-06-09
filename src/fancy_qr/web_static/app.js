const form = document.getElementById("qr-form");
const previewGrid = document.getElementById("preview-grid");
const statusLine = document.getElementById("status-line");
const metricVersion = document.getElementById("metric-version");
const metricAttempt = document.getElementById("metric-attempt");
const metricScan = document.getElementById("metric-scan");

const effectStrength = form.querySelector('input[name="effect_strength"]');
const sizeInput = form.querySelector('input[name="size"]');
const repairAttempts = form.querySelector('input[name="repair_attempts"]');
const seedInput = form.querySelector('input[name="seed"]');
const qrVersionSelect = document.getElementById("qr-version");
const codeTypeSelect = document.getElementById("code-type");
const qrModeSelect = document.getElementById("qr-mode");
const qrModeField = document.getElementById("qr-mode-field");
const qrVersionField = document.getElementById("qr-version-field");
const presetControls = document.getElementById("preset-controls");
const styledControls = document.getElementById("styled-controls");
const randomizeSeed = document.getElementById("randomize-seed");
const generateButton = document.getElementById("generate-button");

for (let version = 1; version <= 40; version += 1) {
  const option = document.createElement("option");
  option.value = String(version);
  option.textContent = `Version ${version}`;
  qrVersionSelect.appendChild(option);
}

function syncLabels() {
  document.getElementById("effect-strength-value").textContent = Number(effectStrength.value).toFixed(2);
  document.getElementById("size-value").textContent = sizeInput.value;
  document.getElementById("repair-attempts-value").textContent = repairAttempts.value;
}

function syncMode() {
  const isQr = codeTypeSelect.value === "qr";
  const isStyled = isQr && qrModeSelect.value === "styled";
  qrModeField.hidden = !isQr;
  qrVersionField.hidden = !isQr;
  presetControls.hidden = !isStyled;
  styledControls.hidden = !isStyled;
  randomizeSeed.hidden = !isStyled;
  generateButton.textContent = isQr ? "Generate QR" : "Generate Barcode";
}

syncLabels();
syncMode();
effectStrength.addEventListener("input", syncLabels);
sizeInput.addEventListener("input", syncLabels);
repairAttempts.addEventListener("input", syncLabels);
codeTypeSelect.addEventListener("change", syncMode);
qrModeSelect.addEventListener("change", syncMode);

randomizeSeed.addEventListener("click", () => {
  seedInput.value = String(Math.floor(Math.random() * 100000));
  queuePreview();
});

let previewTimer = null;

function formPayload() {
  return {
    payload_text: form.payload_text.value,
    code_type: form.code_type.value,
    qr_mode: form.qr_mode.value,
    style_preset: form.style_preset.value,
    qr_version: form.qr_version.value === "" ? null : Number(form.qr_version.value),
    seed: Number(form.seed.value),
    variant: form.variant.value,
    size: Number(form.size.value),
    repair_attempts: Number(form.repair_attempts.value),
    effect_strength: Number(form.effect_strength.value),
    grayscale_preview: form.grayscale_preview.checked,
  };
}

async function renderPreview() {
  statusLine.textContent = codeTypeSelect.value === "qr" ? "Generating QR..." : "Generating barcode...";
  try {
    const response = await fetch("/api/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(formPayload()),
    });
    const data = await response.json();
    if (!response.ok) {
      throw data;
    }
    metricVersion.textContent = data.code_type === "qr" ? `QR version ${data.qr_version}` : data.code_type.toUpperCase();
    metricAttempt.textContent = data.code_type === "qr" && data.attempt_used ? `Repair attempt ${data.attempt_used}` : "";
    metricScan.textContent = data.code_type === "qr" ? (data.assets.every((asset) => asset.decoded) ? "Validated" : "Partial") : "Generated";
    statusLine.textContent = data.code_type === "qr" ? "QR ready." : "Barcode ready.";
    previewGrid.innerHTML = "";
    for (const asset of data.assets) {
      const card = document.createElement("article");
      card.className = "preview-card";
      card.innerHTML = `
        <header>
          <strong>${asset.variant}</strong>
          <span class="badge ${asset.decoded ? "" : "bad"}">${data.code_type === "qr" ? (asset.decoded ? "Scannable" : "Unverified") : "Generated"}</span>
        </header>
        <div class="preview-frame">
          <img src="${asset.png_data_url}" alt="${asset.variant} ${data.code_type} code">
        </div>
        <div class="download-row">
          <a href="${asset.png_data_url}" download="${data.code_type}_${asset.variant}.png">PNG</a>
          <a href="${asset.svg_data_url}" download="${data.code_type}_${asset.variant}.svg">SVG</a>
        </div>
      `;
      previewGrid.appendChild(card);
    }
  } catch (error) {
    metricScan.textContent = "Blocked";
    statusLine.textContent = error.error || "Preview failed.";
    if (error.proposed_version) {
      metricVersion.textContent = `Need V${error.proposed_version}`;
    }
  }
}

function queuePreview() {
  window.clearTimeout(previewTimer);
  previewTimer = window.setTimeout(renderPreview, 260);
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  renderPreview();
});

for (const element of form.elements) {
  if (element instanceof HTMLInputElement || element instanceof HTMLSelectElement || element instanceof HTMLTextAreaElement) {
    element.addEventListener("input", queuePreview);
    element.addEventListener("change", queuePreview);
  }
}

renderPreview();
