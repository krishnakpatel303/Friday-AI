let currentTab = "voice_only";
let currentLang = "hinglish";
let guiSettings = {};

const PRESETS = {
  cyber:   { accent: "#38bdf8", accent_2: "#818cf8", bg_top: "#152544" },
  emerald: { accent: "#34d399", accent_2: "#2dd4bf", bg_top: "#0d2e2a" },
  crimson: { accent: "#fb7185", accent_2: "#f59e0b", bg_top: "#331422" },
};

function applySettingsToDom(s) {
  guiSettings = s;
  const r = document.documentElement.style;
  r.setProperty("--accent", s.accent);
  r.setProperty("--accent-2", s.accent_2);
  r.setProperty("--bg-top", s.bg_top);
  r.setProperty("--orb-size", `${s.orb_size}px`);
  r.setProperty("--font-scale", s.font_scale);
  r.setProperty("--blur", `${s.blur || s.glass_blur || 12}px`);

  document.getElementById("accentInput").value = s.accent;
  document.getElementById("accent2Input").value = s.accent_2;
  document.getElementById("bgTopInput").value = s.bg_top;
  document.getElementById("orbSizeInput").value = s.orb_size;
  document.getElementById("fontScaleInput").value = s.font_scale;
  document.getElementById("blurInput").value = s.glass_blur ?? 12;
  document.getElementById("defaultModeInput").value = s.default_mode || "voice_only";
  document.getElementById("defaultLangInput").value = s.default_lang || "hinglish";
  document.getElementById("pauseMemBtn").textContent = s.pause_memory ? "Memory: Paused" : "Memory: Active";
}

function setTab(tab) {
  currentTab = tab;
  document.getElementById("voiceModeBtn").classList.toggle("active", tab === "voice_only");
  document.getElementById("chatModeBtn").classList.toggle("active", tab === "chat");
  document.getElementById("customModeBtn").classList.toggle("active", tab === "customize");

  document.getElementById("voiceStage").classList.toggle("visible", tab === "voice_only");
  document.getElementById("chatStage").classList.toggle("visible", tab === "chat");
  document.getElementById("customStage").classList.toggle("visible", tab === "customize");

  if (tab === "customize") refreshFacts();
}

function cycleLang() {
  const order = ["hinglish", "hi-IN", "en-IN"];
  currentLang = order[(order.indexOf(currentLang) + 1) % order.length];
  const labels = { hinglish: "Lang: Hinglish", "hi-IN": "Lang: Hindi", "en-IN": "Lang: English" };
  document.getElementById("langBtn").textContent = labels[currentLang];
}

function applyPreset(name) {
  const p = PRESETS[name];
  if (!p) return;
  document.getElementById("accentInput").value = p.accent;
  document.getElementById("accent2Input").value = p.accent_2;
  document.getElementById("bgTopInput").value = p.bg_top;
}

async function saveGui() {
  const payload = {
    accent: document.getElementById("accentInput").value,
    accent_2: document.getElementById("accent2Input").value,
    bg_top: document.getElementById("bgTopInput").value,
    orb_size: Number(document.getElementById("orbSizeInput").value),
    font_scale: Number(document.getElementById("fontScaleInput").value),
    glass_blur: Number(document.getElementById("blurInput").value),
    default_mode: document.getElementById("defaultModeInput").value,
    default_lang: document.getElementById("defaultLangInput").value,
  };
  const updated = await window.pywebview.api.save_gui_settings(payload);
  applySettingsToDom(updated);
  document.getElementById("statusText").textContent = "GUI settings saved.";
}

async function togglePauseMemory() {
  const next = !Boolean(guiSettings.pause_memory);
  const updated = await window.pywebview.api.save_gui_settings({ pause_memory: next });
  applySettingsToDom(updated);
}

async function refreshFacts() {
  const facts = await window.pywebview.api.get_facts();
  const list = document.getElementById("factList");
  list.innerHTML = "";
  if (!facts.length) {
    list.innerHTML = '<div class="status">No saved memory facts yet.</div>';
    return;
  }
  for (const f of facts) {
    const row = document.createElement("div");
    row.className = "fact-item";
    row.innerHTML = `<span><b>${f.key}</b>: ${f.value}</span>`;
    const btn = document.createElement("button");
    btn.textContent = "Forget";
    btn.onclick = async () => {
      await window.pywebview.api.forget_fact(f.key);
      refreshFacts();
    };
    row.appendChild(btn);
    list.appendChild(row);
  }
}

function appendBubble(role, text) {
  const box = document.getElementById("messages");
  const div = document.createElement("div");
  div.className = `msg ${role}`;
  div.textContent = text;
  box.appendChild(div);
  box.scrollTop = box.scrollHeight;
}

async function sendText() {
  const input = document.getElementById("promptInput");
  const text = input.value.trim();
  if (!text) return;
  input.value = "";
  appendBubble("user", text);
  const res = await window.pywebview.api.send_message(text, "chat", currentLang);
  if (res.actions && res.actions.length) {
    appendBubble("assistant", `[Action] ${res.actions.join(" | ")}`);
  }
  appendBubble("assistant", res.reply);
}

async function triggerVoice() {
  const orb = document.getElementById("orb");
  const status = document.getElementById("statusText");
  orb.classList.add("listening");
  status.textContent = "Listening...";
  const res = await window.pywebview.api.voice_command(currentTab === "chat" ? "chat" : "voice_only", currentLang);
  orb.classList.remove("listening");
  status.textContent = res.transcript ? `Heard: "${res.transcript}"` : res.reply;
  if (res.transcript) {
    appendBubble("user", res.transcript);
    appendBubble("assistant", res.reply);
  }
}

async function stopAudio() {
  await window.pywebview.api.stop_voice();
  document.getElementById("statusText").textContent = "Voice stopped.";
}

async function explainClipboard() {
  const status = document.getElementById("statusText");
  status.textContent = "Checking clipboard...";
  const res = await window.pywebview.api.send_message(
    "Read my clipboard and explain what is there clearly.",
    "voice_only",
    currentLang
  );
  status.textContent = res.reply;
}

window.addEventListener("pywebviewready", async () => {
  const s = await window.pywebview.api.get_gui_settings();
  applySettingsToDom(s);
  currentLang = s.default_lang || "hinglish";
  const labels = { hinglish: "Lang: Hinglish", "hi-IN": "Lang: Hindi", "en-IN": "Lang: English" };
  document.getElementById("langBtn").textContent = labels[currentLang] || "Lang: Hinglish";
  if (s.default_mode === "chat") setTab("chat");
});
