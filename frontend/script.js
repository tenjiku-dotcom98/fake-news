const API_URL = "http://127.0.0.1:8000/analyze";

const textarea = document.getElementById("news-text");
const urlInput = document.getElementById("news-url");
const analyzeBtn = document.getElementById("analyze-btn");
const btnLabel = document.getElementById("btn-label");
const btnSpinner = document.getElementById("btn-spinner");

const resultEmpty = document.getElementById("result-empty");
const resultMain = document.getElementById("result-main");
const resultLabel = document.getElementById("result-label");
const resultSub = document.getElementById("result-sub");
const resultConfidence = document.getElementById("result-confidence");
const radarTags = document.getElementById("radar-tags");
const highlightsEl = document.getElementById("highlights");
const metaWords = document.getElementById("meta-words");
const metaExclaim = document.getElementById("meta-exclaim");
const metaQuestions = document.getElementById("meta-questions");

const debateFake = document.getElementById("debate-fake");
const debateReal = document.getElementById("debate-real");
const historyList = document.getElementById("history-list");

let historyItems = [];

function setLoading(isLoading) {
  if (isLoading) {
    btnSpinner.classList.remove("hidden");
    btnLabel.textContent = "Analyzing...";
    analyzeBtn.disabled = true;
    analyzeBtn.classList.add("opacity-60");
  } else {
    btnSpinner.classList.add("hidden");
    btnLabel.textContent = "Analyze";
    analyzeBtn.disabled = false;
    analyzeBtn.classList.remove("opacity-60");
  }
}

function createTag(label, value, kind = "neutral") {
  const span = document.createElement("span");
  span.className =
    "inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-[11px] border backdrop-blur";

  let colorClasses = "";
  if (kind === "danger") {
    colorClasses = "border-rose-500/50 bg-rose-500/10 text-rose-200";
  } else if (kind === "warning") {
    colorClasses = "border-amber-500/50 bg-amber-500/10 text-amber-200";
  } else if (kind === "success") {
    colorClasses = "border-emerald-500/50 bg-emerald-500/10 text-emerald-200";
  } else {
    colorClasses = "border-slate-600/70 bg-slate-900/60 text-slate-200";
  }

  span.className += " " + colorClasses;
  span.textContent = `${label}: ${value}`;
  return span;
}

function renderResult(data) {
  resultEmpty.classList.add("hidden");
  resultMain.classList.remove("hidden");

  const label = data.label === "fake" ? "Likely Fake / Misleading" : "Likely Real / Plausible";
  const confidencePct = Math.round(data.confidence * 100);

  resultLabel.textContent = label;
  resultConfidence.textContent = confidencePct;

  if (data.label === "fake") {
    resultLabel.className = "text-xl font-semibold text-rose-300";
    resultSub.textContent = "Treat this with caution: cross-check with trusted sources.";
  } else {
    resultLabel.className = "text-xl font-semibold text-emerald-300";
    resultSub.textContent = "Looks plausible, but always verify with reputable outlets.";
  }

  // Radar tags
  radarTags.innerHTML = "";
  const s = data.scores.sensationalism;
  const c = data.scores.clickbait;
  const subj = data.scores.subjectivity;

  radarTags.appendChild(createTag("Sensationalism", s.toFixed(2), s > 0.4 ? "danger" : s > 0.2 ? "warning" : "success"));
  radarTags.appendChild(createTag("Clickbait", c.toFixed(2), c > 0.4 ? "danger" : c > 0.2 ? "warning" : "success"));
  radarTags.appendChild(createTag("Subjectivity", subj.toFixed(2), subj > 0.5 ? "danger" : subj > 0.3 ? "warning" : "success"));

  const balance = Math.abs(data.prob_fake - data.prob_real);
  radarTags.appendChild(
    createTag("Model certainty", balance.toFixed(2), balance > 0.4 ? "success" : "warning")
  );

  // Highlights
  highlightsEl.innerHTML = "";
  if (data.highlights && data.highlights.length) {
    data.highlights.forEach((h) => {
      const chip = document.createElement("span");
      chip.className =
        "inline-flex items-center rounded-full border border-indigo-500/60 bg-indigo-500/10 px-2 py-0.5 text-[11px] text-indigo-100";
      chip.textContent = h;
      highlightsEl.appendChild(chip);
    });
  } else {
    const chip = document.createElement("span");
    chip.className =
      "inline-flex items-center rounded-full border border-slate-600/70 bg-slate-900/60 px-2 py-0.5 text-[11px] text-slate-300";
    chip.textContent = "No strong suspicious tokens detected";
    highlightsEl.appendChild(chip);
  }

  // Meta
  metaWords.textContent = data.meta.word_count;
  metaExclaim.textContent = data.meta.exclamation_count;
  metaQuestions.textContent = data.meta.question_mark_count;

  // Debate
  debateFake.innerHTML = "";
  debateReal.innerHTML = "";
  (data.debate.for_fake || []).forEach((item) => {
    const li = document.createElement("li");
    li.textContent = item;
    debateFake.appendChild(li);
  });
  (data.debate.for_real || []).forEach((item) => {
    const li = document.createElement("li");
    li.textContent = item;
    debateReal.appendChild(li);
  });

  // History
  const historyItem = {
    label: data.label,
    confidence: confidencePct,
    sensationalism: s,
    clickbait: c,
    subjectivity: subj,
  };
  historyItems.unshift(historyItem);
  historyItems = historyItems.slice(0, 6);
  renderHistory();
}

function renderHistory() {
  historyList.innerHTML = "";
  if (!historyItems.length) {
    const p = document.createElement("p");
    p.className = "text-slate-500";
    p.textContent = "No checks yet.";
    historyList.appendChild(p);
    return;
  }

  historyItems.forEach((item, idx) => {
    const row = document.createElement("div");
    row.className =
      "flex items-center justify-between rounded-lg bg-slate-900/70 border border-slate-700/70 px-3 py-2";

    const left = document.createElement("div");
    left.className = "flex items-center gap-2";

    const bullet = document.createElement("span");
    bullet.className =
      "h-2.5 w-2.5 rounded-full " +
      (item.label === "fake" ? "bg-rose-400" : "bg-emerald-400");
    left.appendChild(bullet);

    const labelSpan = document.createElement("span");
    labelSpan.className = "text-[11px]";
    labelSpan.textContent = item.label === "fake" ? "Likely fake" : "Likely real";
    left.appendChild(labelSpan);

    const scores = document.createElement("span");
    scores.className = "text-[10px] text-slate-500";
    scores.textContent = `S:${item.sensationalism.toFixed(
      2
    )} C:${item.clickbait.toFixed(2)} Subj:${item.subjectivity.toFixed(2)}`;
    left.appendChild(scores);

    const right = document.createElement("div");
    right.className = "text-[11px] text-slate-300";
    right.textContent = `${item.confidence}%`;

    row.appendChild(left);
    row.appendChild(right);
    historyList.appendChild(row);
  });
}

async function handleAnalyze() {
  const text = textarea.value.trim();
  const url = urlInput.value.trim();

  if (!text && !url) {
    alert("Please provide either text or a URL.");
    return;
  }

  setLoading(true);
  try {
    const body = {};
    if (text) body.text = text;
    if (url) body.url = url;

    const res = await fetch(API_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || "Request failed");
    }

    const data = await res.json();
    renderResult(data);
  } catch (err) {
    console.error(err);
    alert("Error: " + err.message);
  } finally {
    setLoading(false);
  }
}

analyzeBtn.addEventListener("click", handleAnalyze);

// Press Ctrl+Enter in textarea to analyze
textarea.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
    e.preventDefault();
    handleAnalyze();
  }
});

// Initial history
renderHistory();
