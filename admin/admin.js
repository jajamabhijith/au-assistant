/* Admin console (Day 4). Talks to /admin/* with the X-Admin-Key header.
 *
 * The key lives ONLY in the variable below: never in localStorage / sessionStorage / cookies / the URL.
 * It is gone when the tab is closed or reloaded, after IDLE_MS without activity, and at once after a 401.
 * Everything shown from the server is HTML-escaped.
 */
(() => {
  "use strict";
  const IDLE_MS = 15 * 60 * 1000;
  const POLL_MS = 1000;
  let KEY = null;                       // in memory only
  let idleTimer = null;
  let pollTimer = null;
  let currentJob = null;                // {id, next}
  let activePromptText = "";

  const $ = (sel) => document.querySelector(sel);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const when = (t) => (t ? new Date(t).toLocaleString() : "-");
  const badge = (s) => {
    const cls = { succeeded: "ok", active: "ok", ready: "info", running: "info", queued: "info", building: "warn",
                  failed: "bad", cancelled: "warn", skipped: "warn", retired: "", pending: "" }[s] ?? "";
    return `<span class="badge ${cls}">${esc(s)}</span>`;
  };
  const say = (msg) => { $("#status-line").textContent = msg; };

  function table(rows, cols) {
    if (!rows || !rows.length) return '<p class="hint">Nothing to show.</p>';
    const head = cols.map(([, label]) => `<th scope="col">${esc(label)}</th>`).join("");
    const body = rows.map((r) => `<tr>${cols.map(([k, , fmt, cls]) => `<td class="${cls || ""}">${fmt ? fmt(r[k], r) : esc(r[k])}</td>`).join("")}</tr>`).join("");
    return `<div class="table-wrap"><table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>`;
  }

  // ---------- key handling ----------
  function lock(message) {
    KEY = null;
    clearTimeout(idleTimer);
    clearInterval(pollTimer);
    pollTimer = null;
    currentJob = null;
    $("#app").hidden = true;
    $("#login").hidden = false;
    $("#key").value = "";
    const err = $("#login-error");
    err.hidden = !message;
    err.textContent = message || "";
    $("#key").focus();
  }

  function touch() {
    if (!KEY) return;
    clearTimeout(idleTimer);
    idleTimer = setTimeout(() => lock("Locked after 15 minutes without activity."), IDLE_MS);
  }
  ["click", "keydown", "pointermove", "scroll"].forEach((ev) => document.addEventListener(ev, touch, { passive: true }));

  async function api(path, opts = {}) {
    if (!KEY) throw new Error("locked");
    const r = await fetch(path, {
      ...opts,
      headers: { "X-Admin-Key": KEY, ...(opts.body ? { "Content-Type": "application/json" } : {}), ...(opts.headers || {}) },
      cache: "no-store",
    });
    if (r.status === 401 || r.status === 503) {
      const detail = (await r.json().catch(() => ({}))).error;
      lock(r.status === 401 ? "Wrong key." : detail || "Admin API disabled.");
      throw new Error("auth");
    }
    const data = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(data.error || data.detail || `HTTP ${r.status}`);
    return data;
  }

  $("#login-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    KEY = $("#key").value.trim();
    $("#key").value = "";                                  // not left in the field
    try {
      await api("/admin/status");
    } catch (err) {
      if (err.message === "auth") return;                 // lock() already showed the reason
    }
    $("#login").hidden = true;                             // key accepted (other errors show inside the console)
    $("#app").hidden = false;
    touch();
    show("overview");
  });
  $("#lock").addEventListener("click", () => lock("Locked."));

  // ---------- tabs ----------
  const loaders = { overview: loadOverview, refresh: loadRefresh, failures: loadFailures, security: loadSecurity, report: loadReport,
                    prompt: loadPrompt, feedback: loadFeedback };
  document.querySelectorAll("[data-tab]").forEach((b) => b.addEventListener("click", () => show(b.dataset.tab)));

  function show(tab) {
    document.querySelectorAll("[data-tab]").forEach((b) => {
      if (b.dataset.tab === tab) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current");
    });
    document.querySelectorAll("[data-panel]").forEach((p) => { p.hidden = p.dataset.panel !== tab; });
    say("Loading…");
    loaders[tab]().then(() => say("")).catch((e) => e.message !== "auth" && say(`Could not load: ${e.message}`));
    $("#main").focus();
  }

  // ---------- overview ----------
  async function loadOverview() {
    const [st, runs, versions] = await Promise.all([api("/admin/status"), api("/admin/crawl/runs?limit=8"), api("/admin/index/versions")]);
    const active = (st.index || []).find((v) => v.status === "active");
    const lastOk = Object.fromEntries((st.last_success || []).map((x) => [x.kind, x.finished_at]));
    const run = (st.last_run || [])[0];
    const answers = (st.answers_24h || []).reduce((n, x) => n + Number(x.n), 0);
    const fb = st.feedback_7d || {};
    const sec = st.security_24h || [];
    const secTotal = sec.reduce((n, x) => n + Number(x.n), 0);
    const secHigh = sec.filter((x) => x.severity === "high").reduce((n, x) => n + Number(x.n), 0);
    const cards = [
      ["Active index", active ? `v${active.id}` : "none", active ? `${Number(active.chunks).toLocaleString()} chunks · ${when(active.created_at)}` : "run a refresh"],
      ["Last page crawl", when(["manual", "scheduled", "reuse", "single_url"].map((k) => lastOk[k]).filter(Boolean).sort().pop()), "last successful"],
      ["Last sitemap check", when(lastOk.discover), "last successful"],
      ["Last PDF run", when(lastOk.pdf), "last successful"],
      ["Last run", run ? `${run.kind}` : "-", run ? `${run.status} · ${when(run.started_at)}` : ""],
      ["Errors in last run", String(st.errors_last_run ?? 0), "see Crawl failures"],
      ["Answers (24 h)", String(answers), (st.answers_24h || []).map((x) => `${x.status} ${x.n}`).join(" · ")],
      ["Feedback (7 days)", `👍 ${fb.helpful ?? 0} · 👎 ${fb.not_helpful ?? 0}`, ""],
      ["Security events (24 h)", secHigh ? `${secTotal} · ${secHigh} HIGH` : String(secTotal),
       [...new Set(sec.map((x) => x.kind))].join(" · ") || "none", secHigh ? "alert" : ""],
      ["Prompt version", st.prompt_version, "code = built-in"],
      ["Job", st.running_job ? st.running_job.preset : "none running", st.running_job ? st.running_job.status : ""],
      ["Daily refresh", st.schedule && st.schedule.enabled ? `${st.schedule.preset} at ${st.schedule.daily_at}` : "off",
       st.schedule && st.schedule.enabled ? `next ${when(st.schedule.next_at)}${st.schedule.last && st.schedule.last.result ? " · last: " + st.schedule.last.result : ""}` : "set REFRESH_DAILY_AT in .env",
       st.schedule && st.schedule.enabled ? "" : "alert"],
    ];
    $("#cards").innerHTML = cards.map(([k, v, s, cls]) => `<div class="card ${cls || ""}"${cls ? ' role="alert"' : ""}><p class="k">${esc(k)}</p><p class="v">${esc(v)}</p><p class="s">${esc(s)}</p></div>`).join("");
    $("#versions").innerHTML = table(versions, [["id", "Version", (v) => `v${esc(v)}`], ["status", "Status", badge],
      ["chunks", "Chunks", (v) => esc(Number(v || 0).toLocaleString())], ["embed_model", "Model"], ["created_at", "Created", when]]) +
      `<div class="row"><button type="button" class="secondary" id="rollback">Roll back to the previous version</button></div>`;
    $("#rollback").addEventListener("click", () => startJob("rollback"));
    $("#runs").innerHTML = table(runs, [["id", "Run"], ["kind", "Kind"], ["status", "Status", badge], ["started_at", "Started", when],
      ["finished_at", "Finished", when], ["urls_fetched", "Read"], ["urls_changed", "Changed"], ["urls_unchanged", "Unchanged"],
      ["urls_removed", "Removed"], ["urls_failed", "Failed"]]);
    const keys = Object.entries(st.model_keys || {}).flatMap(([m, ks]) => ks.map((k) => ({ model: m, ...k })));
    $("#keys").innerHTML = table(keys, [["model", "Model"], ["key", "Key"], ["state", "State"], ["free_in_s", "Free in (s)"]]);
    fillPresets(st.presets || {});
  }

  // ---------- refresh / jobs ----------
  let presets = {};
  function fillPresets(p) {
    if (Object.keys(presets).length) return;
    presets = p;
    $("#preset").innerHTML = Object.keys(p).map((k) => `<option value="${esc(k)}">${esc(k)}</option>`).join("");
    presetChanged();
  }
  function presetChanged() {
    const v = $("#preset").value;
    $("#preset-help").textContent = presets[v] || "";
    $("#url").hidden = $("#url-label").hidden = v !== "url";
    $("#url").required = v === "url";
  }
  $("#preset").addEventListener("change", presetChanged);

  async function loadRefresh() {
    if (!Object.keys(presets).length) fillPresets((await api("/admin/status")).presets || {});
    await loadJobs();
    const running = (await api("/admin/jobs")).find((j) => j.status === "running" || j.status === "queued");
    if (running && (!currentJob || currentJob.id !== running.id)) follow(running.id);
  }

  async function loadJobs() {
    const jobs = await api("/admin/jobs");
    $("#jobs").innerHTML = table(jobs, [["id", "Job", (v) => `<button type="button" class="secondary" data-job="${esc(v)}">${esc(v)}</button>`],
      ["preset", "Preset"], ["status", "Status", badge], ["created_at", "Started", when], ["finished_at", "Finished", when]]);
    document.querySelectorAll("[data-job]").forEach((b) => b.addEventListener("click", () => follow(b.dataset.job)));
  }

  $("#refresh-form").addEventListener("submit", (e) => { e.preventDefault(); startJob($("#preset").value, $("#url").value.trim()); });

  async function startJob(preset, url) {
    const what = preset === "url" ? `re-read ${url}` : presets[preset] || preset;
    if (!confirm(`Start this job?\n\n${what}`)) return;
    try {
      const job = await api("/admin/refresh", { method: "POST", body: JSON.stringify({ preset, url: url || undefined }) });
      show("refresh");
      follow(job.id);
    } catch (e) { if (e.message !== "auth") say(`Not started: ${e.message}`); }
  }

  function follow(id) {
    clearInterval(pollTimer);
    currentJob = { id, next: 0 };
    $("#log").textContent = "";
    $("#log").hidden = false;
    const tick = async () => {
      try {
        const j = await api(`/admin/jobs/${encodeURIComponent(id)}?since=${currentJob.next}`);
        currentJob.next = j.next;
        $("#job").innerHTML = `<p>Job <code>${esc(j.id)}</code> · ${esc(j.preset)} · ${badge(j.status)}</p>
          <div class="steps">${j.steps.map((s) => `<span>${esc(s.name)} ${badge(s.status)}</span>`).join("")}</div>`;
        if (j.log.length) {
          const box = $("#log");
          const atEnd = box.scrollHeight - box.scrollTop - box.clientHeight < 30;
          box.textContent += j.log.join("\n") + "\n";
          if (atEnd) box.scrollTop = box.scrollHeight;
        }
        const live = j.status === "running" || j.status === "queued";
        $("#cancel").hidden = !live;
        $("#start").disabled = live;
        if (!live) {
          clearInterval(pollTimer);
          pollTimer = null;
          say(`Job ${j.id} ${j.status}.`);
          loadJobs().catch(() => {});
        }
      } catch (e) { clearInterval(pollTimer); pollTimer = null; }
    };
    tick();
    pollTimer = setInterval(tick, POLL_MS);
  }

  $("#cancel").addEventListener("click", async () => {
    if (!currentJob || !confirm("Cancel the running job? The active index is not changed.")) return;
    try { await api(`/admin/jobs/${encodeURIComponent(currentJob.id)}/cancel`, { method: "POST" }); say("Cancelling…"); }
    catch (e) { if (e.message !== "auth") say(e.message); }
  });

  // ---------- security ----------
  async function loadSecurity() {
    const k = $("#sec-kind").value, sv = $("#sec-sev").value;
    const q = new URLSearchParams({ limit: "300", ...(k ? { kind: k } : {}), ...(sv ? { severity: sv } : {}) });
    const rows = await api(`/admin/security?${q}`);
    $("#security").innerHTML = table(rows, [["at", "When", when], ["severity", "Severity", (v) => badge(v === "high" ? "failed" : v === "medium" ? "cancelled" : "pending").replace(/>[^<]+</, `>${esc(v)}<`)],
      ["kind", "Type"], ["detail", "Detail", null, "wrap"], ["client_hash", "Client (hashed)"], ["session_prefix", "Session"],
      ["text_masked", "Message (masked)", null, "wrap"]]);
  }
  ["#sec-kind", "#sec-sev"].forEach((id) => $(id).addEventListener("change", () => loadSecurity().catch((e) => say(e.message))));

  // ---------- failures ----------
  async function loadFailures() {
    const rows = await api("/admin/crawl/failures?limit=300");
    $("#failures").innerHTML = table(rows, [["at", "When", when], ["kind", "Run"], ["http_status", "HTTP"],
      ["url", "Address", (v) => `<a href="${esc(v)}" target="_blank" rel="noopener noreferrer">${esc(v)}</a>`, "wrap"],
      ["error", "Error", null, "wrap"]]);
  }

  // ---------- conflicts & stale (step 7) ----------
  async function loadReport() {
    try {
      const rep = await api("/admin/report");
      $("#report").innerHTML = renderReport(rep);
    } catch (e) {
      if (e.message === "auth") throw e;
      $("#report").innerHTML = `<p class="hint">The report is not available yet (${esc(e.message)}).</p>`;
    }
  }
  function renderReport(rep) {
    const parts = [];
    if (rep.summary) parts.push(`<div class="cards">${Object.entries(rep.summary).map(([k, v]) => `<div class="card"><p class="k">${esc(k)}</p><p class="v">${esc(v)}</p></div>`).join("")}</div>`);
    for (const sec of rep.sections || []) {
      parts.push(`<h3>${esc(sec.title)}</h3>${sec.help ? `<p class="hint">${esc(sec.help)}</p>` : ""}`);
      const cols = (sec.columns || Object.keys((sec.rows || [])[0] || {})).map((c) => [c, c, (v) => (/^https?:\/\//.test(String(v)) ? `<a href="${esc(v)}" target="_blank" rel="noopener noreferrer">${esc(v)}</a>` : esc(v)), "wrap"]);
      parts.push(table(sec.rows || [], cols));
    }
    return parts.join("") || '<p class="hint">Nothing to report.</p>';
  }

  // ---------- prompt versions ----------
  async function loadPrompt() {
    const p = await api("/admin/config/system_prompt");
    activePromptText = p.active_text || "";
    $("#prompt-versions").innerHTML = table(p.versions, [["version", "Version", (v) => esc(v === "code" ? "code (built-in)" : `v${v}`)],
      ["active", "Active", (v) => (v ? badge("active") : "")], ["note", "Note", null, "wrap"], ["chars", "Characters"],
      ["created_at", "Saved", when],
      ["version", "", (v, r) => (r.active ? "" : `<button type="button" class="secondary" data-activate="${esc(v)}">Activate</button>`)]]);
    document.querySelectorAll("[data-activate]").forEach((b) => b.addEventListener("click", async () => {
      const v = b.dataset.activate;
      if (!confirm(`Switch the assistant to prompt ${v === "code" ? "code (built-in)" : "v" + v}?`)) return;
      try { await api(`/admin/config/system_prompt/${encodeURIComponent(v)}/activate`, { method: "POST" }); say(`Prompt ${v} is active.`); await loadPrompt(); }
      catch (e) { if (e.message !== "auth") say(e.message); }
    }));
    if (!$("#prompt-text").value) $("#prompt-text").value = activePromptText;
  }

  $("#prompt-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = $("#prompt-text").value;
    if (text.trim() === activePromptText.trim()) { say("No change from the active version."); return; }
    const activate = $("#prompt-activate").checked;
    if (activate && !confirm("Save and activate this prompt for all answers?")) return;
    try {
      const r = await api("/admin/config/system_prompt", { method: "POST", body: JSON.stringify({ text, note: $("#prompt-note").value || null, activate }) });
      say(`Saved as v${r.version}${r.active ? " and activated" : ""}.`);
      $("#prompt-note").value = "";
      $("#prompt-activate").checked = false;
      await loadPrompt();
    } catch (err) { if (err.message !== "auth") say(`Not saved: ${err.message}`); }
  });

  // ---------- feedback ----------
  async function loadFeedback() {
    const f = $("#fb-filter").value;
    const rows = await api(`/admin/feedback?limit=100${f ? `&helpful=${f}` : ""}`);
    $("#feedback").innerHTML = table(rows, [["at", "When", when], ["helpful", "", (v) => (v ? "👍" : "👎")],
      ["question", "Question (masked)", null, "wrap"], ["answer", "Answer (masked)", (v) => esc(String(v || "").slice(0, 600)), "wrap"],
      ["comment_masked", "Comment", null, "wrap"], ["status", "Status", badge]]);
  }
  $("#fb-filter").addEventListener("change", () => loadFeedback().catch((e) => say(e.message)));

  lock();
})();