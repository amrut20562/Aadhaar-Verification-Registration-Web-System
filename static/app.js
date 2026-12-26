"use strict";

const byId = id => document.getElementById(id);
const modes = document.querySelectorAll("[data-mode]");
const input = byId("file");
const drop = byId("drop");
const form = byId("upload");
const submit = byId("submit");
const result = byId("result");

let mode;
let selected;
let busy = false;

const tasks = {
  verify: {
    title: "Aadhaar verification",
    description: "Compare a card’s photo, text and QR code with your local records.",
    action: "Verify Aadhaar",
    pending: "Checking card…",
    icon: "shield",
    privacy: "Verification images are deleted after processing."
  },
  register: {
    title: "Aadhaar registration",
    description: "Add a generated card to your local records for future checks.",
    action: "Register Aadhaar",
    pending: "Registering card…",
    icon: "user-plus",
    privacy: "Registration saves the image and card data locally."
  }
};

function showError(message = "") {
  const feedback = byId("feedback");
  feedback.hidden = !message;
  feedback.textContent = message;
}

function setBusy(value) {
  busy = value;
  form.setAttribute("aria-busy", value);
  for (const button of [submit, byId("remove"), byId("choose")]) button.disabled = value;
  for (const link of modes) link.setAttribute("aria-disabled", value);
  submit.querySelector("span").textContent = value ? tasks[mode].pending : tasks[mode].action;
  byId("live").textContent = value ? tasks[mode].pending : "";
}

function openTask(task, push = false) {
  mode = task;
  const info = tasks[task];
  if (push) history.pushState(null, "", "?tab=" + task);
  for (const link of modes) {
    if (link.dataset.mode === task) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  document.title = info.title + " · AadhaarCheck";
  byId("title").textContent = info.title;
  byId("description").textContent = info.description;
  document.querySelector(".privacy span").textContent = info.privacy;
  submit.querySelector("use").setAttribute("href", "#i-" + info.icon);
  submit.querySelector("span").textContent = info.action;
  showError();
  form.hidden = false;
  result.hidden = true;
}

function taskFromURL() {
  return new URLSearchParams(location.search).get("tab") === "register" ? "register" : "verify";
}

openTask(taskFromURL());
for (const link of modes) {
  link.addEventListener("click", event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    if (!busy && link.dataset.mode !== mode) openTask(link.dataset.mode, true);
  });
}
window.addEventListener("popstate", () => {
  if (!busy) openTask(taskFromURL());
});

for (const trigger of document.querySelectorAll("[data-dialog]")) {
  trigger.addEventListener("click", () => byId(trigger.dataset.dialog).showModal());
}

function clearImage() {
  if (selected) URL.revokeObjectURL(selected.url);
  selected = null;
  byId("thumbnail").removeAttribute("src");
  byId("filename").textContent = "";
  byId("preview").hidden = true;
  byId("choose").hidden = false;
  byId("upload-title").textContent = "Upload Aadhaar card";
  showError();
}

async function selectImage(files) {
  if (busy || !files.length) return;
  clearImage();
  if (files.length !== 1) return showError("Choose one card image at a time.");
  const file = files[0];
  if (!/\.(jpe?g|png|webp)$/i.test(file.name) || !/^image\/(jpeg|png|webp)$/.test(file.type)) {
    return showError("Choose a JPG, PNG or WebP image.");
  }

  const url = URL.createObjectURL(file);
  selected = { file, url, ready: false };
  const image = byId("thumbnail");
  image.src = url;
  try {
    await image.decode();
  } catch {
    if (selected?.url !== url) return;
    clearImage();
    return showError("This image could not be opened. Try another file.");
  }
  if (selected?.url !== url) return;
  selected.ready = true;
  byId("upload-title").textContent = "Card preview";
  byId("choose").hidden = true;
  byId("preview").hidden = false;
  byId("filename").textContent = file.name;
  byId("filesize").textContent = file.size < 1048576
    ? Math.ceil(file.size / 1024) + " KB"
    : (file.size / 1048576).toFixed(1) + " MB";
  byId("live").textContent = file.name + " selected";
  submit.focus({preventScroll: true});
}

byId("choose").addEventListener("click", () => input.click());
input.addEventListener("change", () => {
  selectImage(input.files);
  input.value = "";
});
byId("remove").addEventListener("click", () => {
  clearImage();
  byId("choose").focus();
});
document.addEventListener("dragover", event => event.preventDefault());
document.addEventListener("drop", event => event.preventDefault());
drop.addEventListener("dragover", () => {
  if (!busy) drop.classList.add("dragging");
});
drop.addEventListener("dragleave", event => {
  if (!drop.contains(event.relatedTarget)) drop.classList.remove("dragging");
});
drop.addEventListener("drop", event => {
  drop.classList.remove("dragging");
  selectImage(event.dataTransfer.files);
});

function showChecks(data) {
  const percent = (value, fallback) => Number.isFinite(value) && value >= 0 ? value + "%" : fallback;
  byId("face").textContent = percent(data.face_match_percent, data.face_detected ? "No match" : "No face");
  byId("ocr").textContent = percent(data.ocr_match_percent, "Unavailable");
  byId("qr").textContent = data.qr_match ? "Matched" : "No match";
  byId("face").classList.toggle("matched", Boolean(data.match_found));
  byId("qr").classList.toggle("matched", Boolean(data.qr_match));
  const details = byId("differences");
  details.open = false;
  details.hidden = !data.mismatched_fields?.length;
  details.querySelector("p").textContent = data.mismatched_fields?.join(", ") || "";
}

function showResult(data) {
  const registered = mode === "register";
  const success = registered || data.match_found;
  const title = byId("result-title");
  const summary = byId("summary");
  result.classList.toggle("warning", !success);
  byId("status-icon").querySelector("use").setAttribute("href", success ? "#i-check" : "#i-close");
  byId("checks").hidden = registered;
  byId("differences").hidden = true;
  byId("saved").hidden = !registered;
  if (registered) {
    title.textContent = "Card registered";
    summary.textContent = "Saved locally and ready to verify.";
    byId("saved").querySelector("span").textContent = data.filename;
    byId("count").textContent = data.record_count + (data.record_count === 1 ? " card" : " cards");
  } else {
    showChecks(data);
    if (success) {
      title.textContent = "Match found";
      summary.textContent = "Matched record · " + data.aadhar_id;
    } else if (!data.face_detected) {
      title.textContent = "No face detected";
      summary.textContent = "Try a clearer image with the whole portrait visible.";
    } else if (data.qr_match) {
      title.textContent = "Face mismatch";
      summary.textContent = "The photo differs from the record linked to this QR code.";
    } else {
      title.textContent = "No match found";
      summary.textContent = "Check the image or register this card first.";
    }
  }
  byId("next").textContent = registered ? "Verify this card" : "Verify another card";
  const canRegister = !registered && data.face_detected && !data.qr_match && !data.match_found;
  const alternate = byId("alternate");
  if (registered) {
    alternate.textContent = "Register another card";
    alternate.onclick = startAgain;
  } else if (canRegister) {
    alternate.textContent = "Register this card";
    alternate.onclick = switchTask;
  } else {
    alternate.textContent = "Review image";
    alternate.onclick = () => {
      openTask(mode);
      byId("remove").focus();
    };
  }
  form.hidden = true;
  result.hidden = false;
  title.focus();
}

function startAgain() {
  clearImage();
  openTask(mode);
  byId("choose").focus();
}
function switchTask() {
  openTask(mode === "register" ? "verify" : "register", true);
  submit.focus();
}
byId("next").addEventListener("click", () => mode === "register" ? switchTask() : startAgain());

form.addEventListener("submit", async event => {
  event.preventDefault();
  if (busy) return;
  if (!selected) return input.click();
  if (!selected.ready) return;

  const body = new FormData();
  body.append("file", selected.file);
  showError();
  setBusy(true);
  try {
    const response = await fetch("/" + mode, { method: "POST", body });
    const data = await response.json();
    if (mode === "verify" && (typeof data.match_found === "boolean" || data.error === "Face does not match")) {
      showResult(data);
    } else if (mode === "register" && response.ok && data.success) {
      showResult(data);
    } else {
      const message = data.error === "No face detected"
        ? "No face detected. Use a clear image with one visible portrait."
        : data.error;
      showError(message || "The card could not be processed. Try another image.");
    }
  } catch {
    showError("Could not get a result. Check the server connection and try again.");
  } finally {
    setBusy(false);
    if (mode !== taskFromURL()) openTask(taskFromURL());
  }
});
