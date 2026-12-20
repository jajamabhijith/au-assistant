/*!
 * AU Bank website assistant - embeddable widget (Day 4)
 *
 *   <script src="https://YOUR-API/widget/au-assistant.js" defer></script>
 *   <au-assistant api-base="https://YOUR-API"></au-assistant>                  chat button (default)
 *   <au-assistant mode="searchbar" api-base="https://YOUR-API"></au-assistant> inline search bar
 *
 * Attributes: api-base, mode (chat | searchbar), language (english | hindi | hinglish), position (right | left),
 *             primary-color (#hex), open (start open, chat mode)
 * Config object (optional, before the script runs or any time):  window.AU_ASSISTANT_CONFIG = { apiBase, language,
 *             primaryColor, position }   or   element.configure({...})
 * JavaScript API: open() close() toggle() ask(text) startJourney(id) setLanguage(lang) newChat()
 * Events (bubble from the element): au-open, au-close, au-answer {detail: response}, au-feedback {detail}
 *
 * No dependencies, no build step. Shadow DOM keeps the host page's CSS out and ours in.
 * Safety: answers are rendered from a small Markdown subset after HTML-escaping (no raw HTML from the model);
 * links open only http(s) and tel: addresses.
 */
(() => {
  "use strict";
  // server-side rendering (Next.js, Angular Universal): no browser here - do nothing, the browser bundle registers it
  if (typeof window === "undefined" || !window.customElements) return;
  if (customElements.get("au-assistant")) return;

  const VERSION = "1.1.5";
  const STORE_PREFIX = "au-assistant:";
  const LANG_TAG = { english: "en", hindi: "hi", hinglish: "hi-Latn" };     // for screen-reader pronunciation
  const MAX_SAVED = 30;                    // messages kept for the tab (sessionStorage), so a page change keeps the chat

  // ---------------- small helpers ----------------
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const safeUrl = (u) => /^(https?:\/\/|tel:)/i.test(String(u || "").trim()) ? String(u).trim() : null;
  const fill = (tpl, values) => String(tpl).replace(/\{(\w+)\}/g, (_, k) => values[k] ?? "");

  const storage = {
    get(key) { try { return JSON.parse(sessionStorage.getItem(key) || "null"); } catch { return null; } },
    set(key, value) { try { sessionStorage.setItem(key, JSON.stringify(value)); } catch { /* private mode: in memory only */ } },
    del(key) { try { sessionStorage.removeItem(key); } catch { /* ignore */ } },
  };

  // Markdown subset -> HTML. Input is escaped first, so the model can never inject markup.
  function inline(text, sources) {
    let t = text;
    t = t.replace(/`([^`]+)`/g, "<code>$1</code>");
    t = t.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    t = t.replace(/(^|[\s(])\*([^*\s][^*]*)\*(?=[\s).,;:!?]|$)/g, "$1<em>$2</em>");
    t = t.replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g, (_, label, url) => `<a href="${url}" target="_blank" rel="noopener noreferrer">${label}</a>`);
    t = t.replace(/\[(\d{1,2})\]/g, (m, n) => {
      const s = sources[Number(n) - 1];
      const url = s && safeUrl(s.url);
      return url ? `<a class="cite" href="${esc(url)}" target="_blank" rel="noopener noreferrer" aria-label="Source ${n}: ${esc(s.title)}">[${n}]</a>` : m;
    });
    t = t.replace(/&lt;br\s*\/?&gt;/gi, "<br>");
    return t;
  }

  function markdown(md, sources = []) {
    const lines = esc(md).replace(/\r/g, "").split("\n");
    const out = [];
    let i = 0;
    const isTableRow = (l) => /^\s*\|.*\|\s*$/.test(l);
    const isSep = (l) => /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$/.test(l);
    const cells = (l) => l.trim().replace(/^\||\|$/g, "").split("|").map((c) => inline(c.trim(), sources));
    while (i < lines.length) {
      const line = lines[i];
      if (!line.trim()) { i++; continue; }
      if (isTableRow(line) && i + 1 < lines.length && isSep(lines[i + 1])) {
        const head = cells(line);
        i += 2;
        const rows = [];
        while (i < lines.length && isTableRow(lines[i])) rows.push(cells(lines[i++]));
        out.push(`<div class="table-wrap" tabindex="0" role="region" aria-label="Table"><table><thead><tr>${head.map((h) => `<th scope="col">${h}</th>`).join("")}</tr></thead><tbody>${rows.map((r) => `<tr>${r.map((c) => `<td>${c}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`);
        continue;
      }
      const h = line.match(/^\s*(#{1,4})\s+(.*)$/);
      if (h) { out.push(`<p class="h">${inline(h[2], sources)}</p>`); i++; continue; }
      if (/^\s*(-{3,}|\*{3,})\s*$/.test(line)) { i++; continue; }
      if (/^\s*([-*•]|\d+[.)])\s+/.test(line)) {
        const ordered = /^\s*\d+[.)]\s+/.test(line);
        const items = [];
        while (i < lines.length && /^\s*([-*•]|\d+[.)])\s+/.test(lines[i])) {
          items.push(inline(lines[i].replace(/^\s*([-*•]|\d+[.)])\s+/, ""), sources));
          i++;
        }
        out.push(`<${ordered ? "ol" : "ul"}>${items.map((x) => `<li>${x}</li>`).join("")}</${ordered ? "ol" : "ul"}>`);
        continue;
      }
      const para = [];
      while (i < lines.length && lines[i].trim() && !isTableRow(lines[i]) && !/^\s*(#{1,4}\s|[-*•]\s|\d+[.)]\s)/.test(lines[i])) para.push(inline(lines[i++].trim(), sources));
      out.push(`<p>${para.join("<br>")}</p>`);
    }
    return out.join("");
  }

  // ---------------- styles ----------------
  const CSS = `
  :host { --au-primary: #6d28d9; --au-primary-ink: #fff; --au-ink: #1f2933; --au-muted: #52606d; --au-line: #d9dee5;
          --au-bg: #fff; --au-soft: #f4f5f7; --au-focus: #1d4ed8; --au-radius: 14px;
          font-family: system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans Devanagari", sans-serif;
          font-size: 15px; line-height: 1.5; color: var(--au-ink); }
  * { box-sizing: border-box; }
  button, input, textarea { font: inherit; color: inherit; }
  button { cursor: pointer; }
  :focus-visible { outline: 3px solid var(--au-focus); outline-offset: 2px; }
  .head :focus-visible, .launcher:focus-visible, .send:focus-visible, .chip.primary:focus-visible { outline-color: #facc15; }
  .sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
  [hidden] { display: none !important; }

  /* launcher (chat mode) */
  .launcher { position: fixed; bottom: 20px; right: 20px; z-index: 2147483000; display: flex; align-items: center; gap: 8px;
              background: var(--au-primary); color: var(--au-primary-ink); border: 0; border-radius: 999px;
              padding: 12px 18px; box-shadow: 0 6px 20px rgba(0,0,0,.18); font-weight: 600; }
  :host([position="left"]) .launcher, :host([position="left"]) .panel { right: auto; left: 20px; }
  .launcher svg { width: 22px; height: 22px; }

  /* panel (chat mode) */
  .panel { position: fixed; bottom: 84px; right: 20px; z-index: 2147483001; width: min(420px, calc(100vw - 40px));
           height: min(640px, calc(100vh - 110px)); background: var(--au-bg); border: 1px solid var(--au-line);
           border-radius: var(--au-radius); box-shadow: 0 12px 40px rgba(0,0,0,.22); display: flex; flex-direction: column; overflow: hidden; }
  .head { display: flex; align-items: center; gap: 8px; padding: 12px 12px 12px 16px; background: var(--au-primary); color: var(--au-primary-ink); }
  .head .titles { flex: 1; min-width: 0; }
  .head .title { font-weight: 700; margin: 0; font-size: 16px; }
  .head .subtitle { font-size: 12.5px; opacity: .92; margin: 0; }
  .icon-btn { background: transparent; border: 0; color: inherit; border-radius: 8px; padding: 8px; display: inline-flex; min-width: 36px; min-height: 36px; align-items: center; justify-content: center; }
  .icon-btn svg { width: 20px; height: 20px; }
  .head select { background: rgba(255,255,255,.15); color: inherit; border: 1px solid rgba(255,255,255,.5); border-radius: 8px; padding: 4px 6px; font-size: 13px; }
  .head select option { color: #1f2933; }
  .log { flex: 1; overflow-y: auto; padding: 14px; display: flex; flex-direction: column; gap: 12px; background: var(--au-soft); }
  .composer { display: flex; gap: 8px; padding: 10px; border-top: 1px solid var(--au-line); background: var(--au-bg); }
  .composer textarea, .bar input { flex: 1; resize: none; border: 1px solid #6b7280; border-radius: 10px; padding: 10px 12px; min-height: 44px; max-height: 120px; background: #fff; }
  .send { background: var(--au-primary); color: var(--au-primary-ink); border: 0; border-radius: 10px; padding: 0 14px; min-width: 44px; min-height: 44px; display: inline-flex; align-items: center; justify-content: center; }
  .send svg { width: 20px; height: 20px; }
  .send:disabled { opacity: .55; cursor: not-allowed; }
  .mic { background: var(--au-bg); color: var(--au-ink, #111827); border: 1px solid #6b7280; border-radius: 10px; min-width: 44px; min-height: 44px; display: inline-flex; align-items: center; justify-content: center; }
  .mic svg { width: 20px; height: 20px; }
  .mic[aria-pressed="true"] { background: #b91c1c; border-color: #b91c1c; color: #fff; animation: pulse 1.2s infinite; }
  .mic:disabled { opacity: .55; cursor: wait; }
  .mic.waiting[aria-pressed="true"] { background: #4b5563; border-color: #4b5563; animation: none; cursor: progress; }
  .icon-btn[aria-pressed="true"] { background: rgba(255,255,255,.2); }
  .disclaimer { font-size: 12px; color: var(--au-muted); padding: 0 12px 10px; background: var(--au-bg); margin: 0; }

  /* messages */
  .msg { max-width: 92%; padding: 10px 12px; border-radius: 12px; word-wrap: break-word; overflow-wrap: anywhere; }
  .msg.user { align-self: flex-end; background: var(--au-primary); color: var(--au-primary-ink); border-bottom-right-radius: 4px; white-space: pre-wrap; }
  .msg.bot { align-self: flex-start; background: var(--au-bg); border: 1px solid var(--au-line); border-bottom-left-radius: 4px; width: 92%; }
  .msg.bot p { margin: 0 0 8px; } .msg.bot p:last-child { margin-bottom: 0; }
  .msg.bot .h { font-weight: 700; margin-top: 4px; }
  .msg.bot ul, .msg.bot ol { margin: 0 0 8px; padding-left: 20px; }
  .msg.bot a { color: #1d4ed8; }
  .msg.bot a.cite { font-size: 12px; text-decoration: none; font-weight: 600; vertical-align: super; line-height: 0; }
  .table-wrap { overflow-x: auto; margin: 6px 0 8px; border: 1px solid var(--au-line); border-radius: 8px; }
  table { border-collapse: collapse; width: 100%; font-size: 13.5px; }
  th, td { padding: 6px 8px; border-bottom: 1px solid var(--au-line); text-align: left; vertical-align: top; }
  th { background: var(--au-soft); font-weight: 600; }
  .steps { font-size: 13px; color: var(--au-muted); display: flex; align-items: center; gap: 8px; }
  .dot { width: 8px; height: 8px; border-radius: 50%; background: var(--au-primary); animation: pulse 1s infinite ease-in-out; flex: none; }
  @keyframes pulse { 50% { opacity: .3; } }
  @media (prefers-reduced-motion: reduce) { .dot, .mic[aria-pressed="true"] { animation: none; } * { scroll-behavior: auto !important; transition: none !important; } }

  .sources { margin-top: 10px; border-top: 1px solid var(--au-line); padding-top: 8px; font-size: 13px; }
  .sources .label, .chips-label { font-weight: 600; font-size: 12.5px; color: var(--au-muted); margin: 0 0 4px; }
  .sources ol { margin: 0; padding-left: 18px; }
  .sources li { margin-bottom: 3px; }
  .sources .date { color: var(--au-muted); }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
  .chip { background: #fff; border: 1px solid #6b7280; border-radius: 999px; padding: 8px 14px; font-size: 13.5px; text-align: left; min-height: 36px; }
  .chip:hover { background: var(--au-soft); }
  .chip.primary { background: var(--au-primary); color: var(--au-primary-ink); border-color: var(--au-primary); }
  .actions { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
  .action { display: inline-block; background: var(--au-primary); color: var(--au-primary-ink) !important; text-decoration: none; border-radius: 8px; padding: 6px 12px; font-size: 13.5px; font-weight: 600; }
  .feedback { display: flex; align-items: center; gap: 6px; margin-top: 10px; font-size: 13px; color: var(--au-muted); flex-wrap: wrap; }
  .feedback button { background: #fff; border: 1px solid #6b7280; border-radius: 8px; padding: 6px 12px; font-size: 13px; min-height: 32px; }
  .feedback button[aria-pressed="true"] { background: var(--au-primary); color: var(--au-primary-ink); border-color: var(--au-primary); }
  .feedback form { display: flex; gap: 6px; width: 100%; margin-top: 4px; }
  .feedback textarea { flex: 1; border: 1px solid #6b7280; border-radius: 8px; padding: 6px 8px; min-height: 36px; resize: vertical; }
  .welcome .greet { margin: 0 0 8px; }
  .journey-title { font-weight: 600; margin: 0 0 6px; }

  /* search bar mode */
  .bar-wrap { position: relative; width: 100%; }
  .bar { display: flex; gap: 8px; }
  .results { position: absolute; left: 0; right: 0; top: calc(100% + 8px); z-index: 2147482000; background: var(--au-bg);
             border: 1px solid var(--au-line); border-radius: var(--au-radius); box-shadow: 0 12px 40px rgba(0,0,0,.18);
             max-height: min(70vh, 620px); overflow-y: auto; padding: 14px; }
  .results .msg.bot { width: 100%; max-width: 100%; border: 0; padding: 0; }
  .results-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 8px; }
  .results-head .q { font-weight: 600; margin: 0; }
  .results-foot { display: flex; gap: 8px; margin-top: 10px; flex-wrap: wrap; }

  /* phones: the chat panel takes the whole screen */
  @media (max-width: 600px) {
    .panel { inset: 0; width: 100vw; height: 100dvh; max-height: none; border-radius: 0; border: 0; bottom: 0; right: 0; left: 0; }
    .launcher { bottom: 14px; right: 14px; }
    .launcher .label { display: none; }
    .results { position: fixed; inset: 0; max-height: none; border-radius: 0; top: 0; }
    .composer textarea, .bar input, .feedback textarea { font-size: 16px; }
    .chip { min-height: 44px; }
  }`;

  const ICON = {
    chat: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z"/></svg>',
    close: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>',
    send: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M4 12l16-8-6 16-2-6-8-2z"/></svg>',
    search: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>',
    reset: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/></svg>',
    mic: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/></svg>',
    stop: '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><rect x="7" y="7" width="10" height="10" rx="2"/></svg>',
    speaker: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M4 10v4h4l5 4V6L8 10H4z"/><path d="M16 9a4 4 0 0 1 0 6M18.5 6.5a8 8 0 0 1 0 11"/></svg>',
  };
  // voice: languages for the browser's own recognition / speech (fallback when the server has no speech-to-text)
  const SPEECH_TAG = { english: "en-IN", hindi: "hi-IN", hinglish: "en-IN" };
  const MAX_RECORD_MS = 30000;
  // Speech in short pieces (sentences; long ones split at commas, then at spaces) - nothing is dropped
  function speechPieces(text, max = 200) {
    const out = [];
    for (const sentence of text.split(/(?<=[.!?।])\s+/)) {          // "3.50%" stays whole: a stop needs a space after it
      let rest = sentence.trim();
      while (rest.length > max) {
        let cut = Math.max(rest.lastIndexOf(", ", max), rest.lastIndexOf("; ", max), rest.lastIndexOf(": ", max));
        if (cut < max / 3) cut = rest.lastIndexOf(" ", max);
        if (cut < 1) cut = max;
        out.push(rest.slice(0, cut + 1).trim());
        rest = rest.slice(cut + 1).trim();
      }
      if (rest) out.push(rest);
    }
    return out;
  }

  // Shared per API address, so the search bar and the chat button on one page continue the same conversation.
  const instances = new Set();

  class AUAssistant extends HTMLElement {
    static get observedAttributes() { return ["language", "primary-color", "api-base", "mode"]; }

    constructor() {
      super();
      this.root = this.attachShadow({ mode: "open" });
      this.cfg = null;            // /v1/config for the current language
      this.isOpen = false;
      this.busy = false;
      this.journey = null;        // {def, step, values}
      this.controller = null;
      this.voice = "";            // "" | "recording" | "transcribing"
      this.recorder = null;       // MediaRecorder (server speech-to-text) or SpeechRecognition (browser)
      this.options = Object.assign({}, window.AU_ASSISTANT_CONFIG || {});
      // built once: styles, the part that re-renders, and a live region that survives re-renders (screen readers)
      this.root.innerHTML = `<style>${CSS}</style><div class="app"></div><div class="live sr" aria-live="polite" aria-atomic="true"></div>`;
      this.app = this.root.querySelector(".app");
      this.root.addEventListener("keydown", (e) => this.onKey(e));
      // Esc also works when focus has moved out to the page (desktop panel is not modal), but never steals
      // Esc from a field of the host page
      this._docKey = (e) => {
        if (e.key !== "Escape" || !(this.isOpen || this.resultsOpen) || e.defaultPrevented) return;
        const a = document.activeElement;
        if (a === this || a === document.body || !a || a === document.documentElement) { e.preventDefault(); this.close(); }
      };
    }

    // ---------- settings ----------
    get apiBase() { return (this.getAttribute("api-base") ?? this.options.apiBase ?? "").replace(/\/+$/, ""); }
    get mode() { return (this.getAttribute("mode") || this.options.mode || "chat") === "searchbar" ? "searchbar" : "chat"; }
    get language() { return this.getAttribute("language") || this.options.language || "english"; }
    get storeKey() { return STORE_PREFIX + (this.apiBase || location.origin); }
    get state() { return storage.get(this.storeKey) || { sid: null, messages: [] }; }
    set state(v) { v.messages = v.messages.slice(-MAX_SAVED); storage.set(this.storeKey, v); }
    get s() { return (this.cfg && this.cfg.strings) || {}; }

    configure(opts = {}) {
      Object.assign(this.options, opts);
      if (opts.primaryColor) this.setAttribute("primary-color", opts.primaryColor);
      if (opts.position) this.setAttribute("position", opts.position);
      if (opts.language) this.setLanguage(opts.language); else this.render();
      return this;
    }

    connectedCallback() {
      instances.add(this);
      document.addEventListener("keydown", this._docKey);
      const color = this.getAttribute("primary-color") || this.options.primaryColor;
      if (color) this.style.setProperty("--au-primary", color);
      if (!this.getAttribute("position") && this.options.position) this.setAttribute("position", this.options.position);
      this.loadConfig().then(() => {
        this.render();
        if (this.hasAttribute("open") && this.mode === "chat") this.open();
      });
    }

    disconnectedCallback() {
      instances.delete(this);
      document.removeEventListener("keydown", this._docKey);
      if (this.controller) this.controller.abort();
      this.stopVoice(true);
      this.stopSpeaking();
    }

    attributeChangedCallback(name, oldV, newV) {
      if (!this.isConnected || oldV === newV) return;
      if (name === "primary-color" && newV) this.style.setProperty("--au-primary", newV);
      if (name === "language") this.loadConfig().then(() => this.render());
      if (name === "mode") this.render();
    }

    async loadConfig() {
      try {
        const r = await fetch(`${this.apiBase}/v1/config?language=${encodeURIComponent(this.language)}`);
        if (!r.ok) throw new Error(String(r.status));
        this.cfg = await r.json();
      } catch {
        this.cfg = this.cfg || { strings: { title: "Assistant", open: "Ask", close: "Close", send: "Send", placeholder: "Ask a question",
          error: "Sorry, the assistant is not available right now.", sources: "Sources", steps: {} }, suggested: [], journeys: [],
          languages: [], limits: { max_chars: 1500 }, features: {} };
      }
    }

    // ---------- public API ----------
    open() {
      if (this.mode !== "chat") return this.root.querySelector(".bar input")?.focus();
      this.isOpen = true;
      if (window.matchMedia("(max-width: 600px)").matches) { this._overflow = document.documentElement.style.overflow; document.documentElement.style.overflow = "hidden"; }
      this.render();
      this.dispatchEvent(new CustomEvent("au-open", { bubbles: true, composed: true }));
      requestAnimationFrame(() => this.root.querySelector(".composer textarea")?.focus());
    }

    close() {
      this.stopVoice(true);
      this.stopSpeaking();
      if (this.mode !== "chat") return this.closeResults();
      this.isOpen = false;
      if (this._overflow !== undefined) { document.documentElement.style.overflow = this._overflow; this._overflow = undefined; }
      this.render();
      this.dispatchEvent(new CustomEvent("au-close", { bubbles: true, composed: true }));
      requestAnimationFrame(() => this.root.querySelector(".launcher")?.focus());
    }

    toggle() { return this.isOpen ? this.close() : this.open(); }

    async setLanguage(lang) { this.setAttribute("language", lang); }

    newChat() {
      if (this.controller) this.controller.abort();
      this.stopSpeaking();
      this.state = { sid: null, messages: [] };
      this.journey = null;
      instances.forEach((w) => w.render());
    }

    startJourney(id) {
      const def = (this.cfg?.journeys || []).find((j) => j.id === id);
      if (!def) return;
      if (this.mode === "chat" && !this.isOpen) this.open();
      this.journey = { def, step: 0, values: {} };
      this.render();
      this.focusFirst(".journey .chip");
    }

    async ask(text) {
      text = String(text || "").trim();
      if (!text || this.busy) return;
      this.stopSpeaking();
      const max = this.cfg?.limits?.max_chars || 1500;
      if (text.length > max) { this.announce(fill(this.s.too_long || "Too long", { max })); return; }
      if (this.mode === "chat" && !this.isOpen) this.open();
      this.journey = null;
      const st = this.state;
      st.messages.push({ role: "user", text });
      st.messages.push({ role: "bot", pending: true, step: null });
      this.state = st;
      this.busy = true;
      this.lastQuestion = text;
      instances.forEach((w) => w.render());
      if (this.mode === "searchbar") this.showResults();
      this.announce(this.s.thinking || "…");

      this.controller = new AbortController();
      let answer = null;
      try {
        const r = await fetch(`${this.apiBase}/v1/chat/stream`, {
          method: "POST", headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
          body: JSON.stringify({ message: text, session_id: st.sid || undefined, channel: "web" }),
          signal: this.controller.signal,
        });
        if (!r.ok || !r.body) throw new Error(`HTTP ${r.status}`);
        const reader = r.body.getReader();
        const dec = new TextDecoder();
        let buf = "";
        for (;;) {
          const { value, done } = await reader.read();
          if (done) break;
          buf += dec.decode(value, { stream: true });
          let cut;
          while ((cut = buf.indexOf("\n\n")) >= 0) {
            const block = buf.slice(0, cut);
            buf = buf.slice(cut + 2);
            const ev = (block.match(/^event: (.*)$/m) || [])[1];
            const data = (block.match(/^data: (.*)$/m) || [])[1];
            if (!ev || !data) continue;
            let d; try { d = JSON.parse(data); } catch { continue; }
            if (ev === "session") this.updateLast((m, s) => { s.sid = d.session_id; });
            else if (ev === "step") this.updateLast((m) => { m.step = d.node; });
            else if (ev === "answer") answer = d;
          }
        }
        if (!answer) throw new Error("no answer");
        this.updateLast((m, s) => { Object.assign(m, { pending: false, step: null, data: answer }); s.sid = answer.session_id; });
        this.announce(answer.answer.replace(/[*#|`]/g, "").slice(0, 400));
        if (this.state.speak) this.speak(answer.answer, answer.language);
        this.dispatchEvent(new CustomEvent("au-answer", { bubbles: true, composed: true, detail: answer }));
      } catch (e) {
        if (e.name === "AbortError") return;
        this.updateLast((m) => { Object.assign(m, { pending: false, error: true }); });
        this.announce(this.s.error || "Error");
      } finally {
        this.busy = false;
        this.controller = null;
        instances.forEach((w) => w.render());
      }
    }

    // ---------- voice ----------
    // "server": record and send to /v1/voice/transcribe (Whisper) · "browser": the browser's own recognition ·
    // "": no microphone button
    voiceMode() {
      if (typeof navigator === "undefined") return "";
      if (this.cfg?.features?.voice && !this._serverVoiceDown && navigator.mediaDevices?.getUserMedia && window.MediaRecorder) return "server";
      return (window.SpeechRecognition || window.webkitSpeechRecognition) ? "browser" : "";
    }

    toggleVoice() {
      if (this.voice === "recording") return this.stopVoice(false);
      if (this.voice === "transcribing") {          // a second press while the text is coming: cancel
        if (this._voiceAbort) this._voiceAbort.abort();
        this.stopVoice(true);
        return this.setVoice("", "");
      }
      if (this.busy) return;
      this.stopSpeaking();
      if (this.voiceMode() === "server") this.startRecording(); else this.startRecognition();
    }

    setVoice(v, msg) {
      this.voice = v;
      this.render();
      if (msg) this.announce(msg);
      requestAnimationFrame(() => this.root.querySelector('[data-key="mic"]')?.focus());
    }

    async startRecording() {
      let stream;
      try { stream = await navigator.mediaDevices.getUserMedia({ audio: true }); }
      catch (e) { return this.announce(e && e.name === "NotAllowedError" ? this.s.mic_denied : this.s.voice_error); }
      const type = ["audio/webm;codecs=opus", "audio/webm", "audio/ogg;codecs=opus", "audio/mp4"]
        .find((t) => window.MediaRecorder.isTypeSupported && MediaRecorder.isTypeSupported(t)) || "";
      const rec = new MediaRecorder(stream, type ? { mimeType: type } : undefined);
      const chunks = [];
      rec.ondataavailable = (e) => { if (e.data && e.data.size) chunks.push(e.data); };
      rec.onstop = () => {
        stream.getTracks().forEach((t) => t.stop());
        clearTimeout(this._recTimer);
        if (rec._cancelled) return;
        this.sendAudio(new Blob(chunks, { type: (rec.mimeType || type || "audio/webm").split(";")[0] }));
      };
      this.recorder = rec;
      rec.start();
      this._recTimer = setTimeout(() => this.stopVoice(false), MAX_RECORD_MS);
      this.setVoice("recording", this.s.listening);
    }

    async sendAudio(blob) {
      this.recorder = null;
      this.setVoice("transcribing", this.s.transcribing);
      let text = "";
      const abort = new AbortController();
      this._voiceAbort = abort;
      const limit = setTimeout(() => abort.abort(), 25000);    // never leave the button waiting for long
      try {
        const r = await fetch(`${this.apiBase}/v1/voice/transcribe?language=${encodeURIComponent(this.language)}`,
          { method: "POST", headers: { "Content-Type": blob.type || "audio/webm" }, body: blob, signal: abort.signal });
        if (!r.ok) throw Object.assign(new Error(`HTTP ${r.status}`), { status: r.status });
        text = ((await r.json()).text || "").trim();
      } catch (e) {
        clearTimeout(limit);
        this._voiceAbort = null;
        if (this.voice !== "transcribing") return;        // cancelled by the user
        // server speech-to-text off or failing (502/503): from now on use the browser's own recognition, if any
        if ([502, 503].includes(e && e.status) && (window.SpeechRecognition || window.webkitSpeechRecognition)) {
          this._serverVoiceDown = true;
          this.setVoice("", this.s.voice_retry || this.s.voice_error);
          return;
        }
        this.setVoice("", this.s.voice_error);
        return;
      }
      clearTimeout(limit);
      this._voiceAbort = null;
      if (this.voice !== "transcribing") return;          // cancelled while the text was on its way
      this.setVoice("", "");
      if (text) this.heard(text); else this.announce(this.s.voice_error);
    }

    startRecognition() {
      const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SR) return;
      const rec = new SR();
      rec.lang = SPEECH_TAG[this.language] || "en-IN";
      rec.interimResults = false;
      rec.maxAlternatives = 1;
      let heard = "";
      rec.onresult = (e) => { heard = Array.from(e.results).map((r) => r[0].transcript).join(" ").trim(); };
      rec.onerror = (e) => { rec._error = e.error; };
      rec.onend = () => {
        this.recorder = null;
        if (rec._cancelled) return;
        this.setVoice("", heard ? "" : (rec._error === "not-allowed" ? this.s.mic_denied : this.s.voice_error));
        if (heard) this.heard(heard);
      };
      this.recorder = rec;
      try { rec.start(); } catch (e) { this.recorder = null; return this.announce(this.s.voice_error); }
      this.setVoice("recording", this.s.listening);
    }

    // the recognised text goes into the input box for the customer to check and send: speech recognition can mishear,
    // and a model can even "hear" a question in silence - nothing is asked without the customer seeing it first
    heard(text) {
      requestAnimationFrame(() => {
        const el = this.root.querySelector('[data-key="input"]');
        if (!el) return this.ask(text);
        el.value = text;
        el.focus();
        try { el.setSelectionRange(text.length, text.length); } catch (e) { /* search inputs */ }
        this.announce(this.s.voice_check || "");
      });
    }

    stopVoice(cancel) {
      const rec = this.recorder;
      if (!rec) { if (cancel && this.voice) { this.voice = ""; } return; }
      if (cancel) rec._cancelled = true;
      clearTimeout(this._recTimer);
      try { rec.state !== undefined ? (rec.state !== "inactive" && rec.stop()) : rec.stop(); } catch (e) { /* already stopped */ }
      if (cancel) { this.recorder = null; this.voice = ""; }
    }

    // spoken answers (the browser's own speech; off by default, remembered for the conversation)
    canSpeak() { return typeof window !== "undefined" && "speechSynthesis" in window; }

    toggleSpeak() {
      const st = this.state;
      st.speak = !st.speak;
      this.state = st;
      if (!st.speak) this.stopSpeaking();
      instances.forEach((w) => w.render());
      this.announce(st.speak ? this.s.speak_on : this.s.speak_off);
      if (st.speak) {                               // turning it on reads the latest answer at once
        const last = [...st.messages].reverse().find((m) => m.role === "bot" && m.data && m.data.answer);
        if (last) this.speak(last.data.answer, last.data.language);
      }
      requestAnimationFrame(() => this.root.querySelector('[data-key="speak"]')?.focus());
    }

    speak(text, language) {
      if (!this.canSpeak()) return;
      const plain = String(text || "")
        .replace(/\[(\d+)\]/g, "").replace(/https?:\/\/\S+/g, "")
        .replace(/^\s*\|?\s*:?-{2,}.*$/gm, "").replace(/[|*#`_>]/g, " ")
        .replace(/\s+/g, " ").trim().slice(0, 2500);
      if (!plain) return;
      const synth = window.speechSynthesis;
      const lang = SPEECH_TAG[language] || SPEECH_TAG[this.language] || "en-IN";
      const pieces = speechPieces(plain);
      this.stopSpeaking();
      this._speakTimer = setTimeout(() => {           // Chrome drops a speak() that follows cancel() at once
        const voices = synth.getVoices();
        const voice = voices.find((x) => x.lang === lang) || voices.find((x) => x.lang && x.lang.startsWith(lang.slice(0, 2)));
        // keep every utterance referenced until it ends: Chrome can garbage-collect them and go silent mid-way
        this._utterances = pieces.map((piece) => {
          const u = new SpeechSynthesisUtterance(piece);
          u.lang = lang;
          if (voice) u.voice = voice;
          return u;
        });
        const last = this._utterances[this._utterances.length - 1];
        last.onend = last.onerror = () => { clearInterval(this._keepAlive); this._utterances = null; };
        this._utterances.forEach((u) => synth.speak(u));
        // Chrome's online voices stop after ~15 s unless nudged
        clearInterval(this._keepAlive);
        this._keepAlive = setInterval(() => {
          if (!synth.speaking) { clearInterval(this._keepAlive); return; }
          synth.pause(); synth.resume();
        }, 10000);
      }, 120);
    }

    stopSpeaking() {
      clearTimeout(this._speakTimer);
      clearInterval(this._keepAlive);
      this._utterances = null;
      if (this.canSpeak()) window.speechSynthesis.cancel();
    }

    micHtml() {
      if (!this.voiceMode()) return "";
      const s = this.s;
      const rec = this.voice === "recording";
      const wait = this.voice === "transcribing";                    // pressing it now cancels
      const label = rec ? s.voice_stop : wait ? (s.voice_cancel || s.voice_stop) : s.voice_start;
      return `<button class="mic${wait ? " waiting" : ""}" type="button" data-act="mic" data-key="mic" aria-pressed="${rec || wait}" ${this.busy && !this.voice ? "disabled" : ""}
        aria-label="${esc(label)}" title="${esc(label)}">${rec || wait ? ICON.stop : ICON.mic}</button>`;
    }

    // ---------- internals ----------
    updateLast(fn) {
      const st = this.state;
      const m = st.messages[st.messages.length - 1];
      if (m) fn(m, st);
      this.state = st;
      instances.forEach((w) => w.render());
    }

    announce(text) {
      const live = this.root.querySelector(".live");
      if (live) { live.textContent = ""; setTimeout(() => { live.textContent = text; }, 50); }
    }

    focusFirst(sel) { requestAnimationFrame(() => this.root.querySelector(sel)?.focus()); }

    showResults() { this.resultsOpen = true; this.render(); }
    closeResults() { this.resultsOpen = false; this.render(); this.root.querySelector(".bar input")?.focus(); }

    async sendFeedback(messageId, helpful, comment) {
      try {
        await fetch(`${this.apiBase}/v1/feedback`, { method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ message_id: messageId, helpful, comment: comment || undefined }) });
      } catch { /* feedback is best effort */ }
      const st = this.state;
      const m = st.messages.find((x) => x.data && x.data.message_id === messageId);
      if (m) { m.feedback = { helpful, sent: comment !== null }; this.state = st; }   // null = vote only, comment box stays
      this.dispatchEvent(new CustomEvent("au-feedback", { bubbles: true, composed: true, detail: { message_id: messageId, helpful } }));
      instances.forEach((w) => w.render());
    }

    // ---------- rendering ----------
    render() {
      if (!this.cfg) return;
      const scroll = this.root.querySelector(".log, .results");
      const atBottom = !scroll || scroll.scrollHeight - scroll.scrollTop - scroll.clientHeight < 40;
      const active = this.root.activeElement;
      const activeKey = active && active.dataset ? active.dataset.key : null;
      const draft = this.root.querySelector(".composer textarea, .bar input")?.value || "";

      this.app.setAttribute("lang", LANG_TAG[this.cfg.language] || "en");
      this.app.innerHTML = this.mode === "searchbar" ? this.searchbarHtml() : this.chatHtml();
      const input = this.root.querySelector(".composer textarea, .bar input");
      if (input) input.value = draft;
      this.bind();
      const box = this.root.querySelector(".log, .results");
      if (box && atBottom) box.scrollTop = box.scrollHeight;
      if (activeKey) {                       // keep keyboard focus; if that control is gone, go back to the input
        const again = this.root.querySelector(`[data-key="${activeKey}"]`);
        if (again) again.focus();
        else if (this.isOpen || this.resultsOpen) this.root.querySelector('[data-key="input"]')?.focus();
      }
    }

    chatHtml() {
      const s = this.s;
      if (!this.isOpen) {
        return `<button class="launcher" type="button" data-act="open" data-key="launcher" aria-haspopup="dialog" aria-expanded="false" aria-label="${esc(s.open)}">
          ${ICON.chat}<span class="label">${esc(s.open)}</span></button>`;
      }
      const langs = (this.cfg.languages || []).map((l) => `<option value="${esc(l.code)}" ${l.code === this.cfg.language ? "selected" : ""}>${esc(l.label)}</option>`).join("");
      return `
        <button class="launcher" type="button" data-act="close" data-key="launcher" aria-haspopup="dialog" aria-expanded="true" aria-label="${esc(s.close)}">${ICON.chat}<span class="label">${esc(s.close)}</span></button>
        <section class="panel" role="dialog" aria-modal="${window.matchMedia("(max-width: 600px)").matches}" aria-labelledby="au-title">
          <div class="head">
            <div class="titles"><h2 class="title" id="au-title">${esc(s.title)}</h2><p class="subtitle">${esc(s.subtitle || "")}</p></div>
            ${langs ? `<label class="sr" for="au-lang">${esc(s.language || "Language")}</label><select id="au-lang" data-key="lang">${langs}</select>` : ""}
            ${this.canSpeak() ? `<button class="icon-btn" type="button" data-act="speak" data-key="speak" aria-pressed="${!!this.state.speak}" aria-label="${esc(this.state.speak ? s.speak_off : s.speak_on)}" title="${esc(this.state.speak ? s.speak_off : s.speak_on)}">${ICON.speaker}</button>` : ""}
            <button class="icon-btn" type="button" data-act="new" data-key="new" aria-label="${esc(s.new_chat || "New chat")}" title="${esc(s.new_chat || "New chat")}">${ICON.reset}</button>
            <button class="icon-btn" type="button" data-act="close" data-key="close" aria-label="${esc(s.close)}" title="${esc(s.close)}">${ICON.close}</button>
          </div>
          <div class="log" role="region" aria-label="${esc(s.title)}" tabindex="0">${this.conversationHtml()}</div>
          <form class="composer" data-act="submit">
            <label class="sr" for="au-input">${esc(s.placeholder)}</label>
            <textarea id="au-input" data-key="input" rows="1" maxlength="${this.cfg.limits?.max_chars || 1500}" placeholder="${esc(s.placeholder)}"></textarea>
            ${this.micHtml()}
            <button class="send" type="submit" data-key="send" aria-label="${esc(s.send)}" ${this.busy ? "disabled" : ""}>${ICON.send}</button>
          </form>
          <p class="disclaimer">${esc(s.disclaimer || "")}</p>
        </section>`;
    }

    conversationHtml() {
      const st = this.state;
      const parts = [];
      if (!st.messages.length && !this.journey) parts.push(this.welcomeHtml());
      st.messages.forEach((m, idx) => parts.push(m.role === "user" ? `<div class="msg user">${esc(m.text)}</div>` : this.botHtml(m, idx)));
      if (this.journey) parts.push(this.journeyHtml());
      return parts.join("");
    }

    welcomeHtml() {
      const s = this.s;
      const sug = (this.cfg.suggested || []).map((q, i) => `<button class="chip" type="button" data-ask="${esc(q)}" data-key="sug${i}">${esc(q)}</button>`).join("");
      const jr = (this.cfg.journeys || []).map((j) => `<button class="chip primary" type="button" data-journey="${esc(j.id)}" data-key="j-${esc(j.id)}">${esc(j.title)}</button>`).join("");
      return `<div class="msg bot welcome"><p class="greet">${esc(s.greeting || "")}</p>
        ${jr ? `<p class="chips-label">${esc(s.journeys || "")}</p><div class="chips">${jr}</div>` : ""}
        ${sug ? `<p class="chips-label" style="margin-top:10px">${esc(s.suggested || "")}</p><div class="chips">${sug}</div>` : ""}</div>`;
    }

    journeyHtml() {
      const { def, step } = this.journey;
      const st = def.steps[step];
      const s = this.s;
      const opts = st.options.map((o, i) => `<button class="chip" type="button" data-opt="${i}" data-key="opt${i}">${esc(o.label)}</button>`).join("");
      return `<div class="msg bot journey"><p class="journey-title">${esc(def.title)}</p><p>${esc(st.prompt)}</p>
        <div class="chips">${opts}</div>
        <div class="chips">${step > 0 ? `<button class="chip" type="button" data-act="j-back" data-key="jback">← ${esc(s.back)}</button>` : ""}
        <button class="chip" type="button" data-act="j-cancel" data-key="jcancel">${esc(s.restart)}</button></div></div>`;
    }

    botHtml(m, idx) {
      const s = this.s;
      if (m.pending) {
        const label = (m.step && s.steps && s.steps[m.step]) || s.thinking || "…";
        return `<div class="msg bot" aria-busy="true"><div class="steps"><span class="dot" aria-hidden="true"></span><span>${esc(label)}</span></div></div>`;
      }
      if (m.error || !m.data) return `<div class="msg bot" role="alert">${esc(s.error)}</div>`;
      const d = m.data;
      const src = d.sources || [];
      const sources = src.length ? `<div class="sources"><p class="label">${esc(s.sources)}</p><ol>${src.map((x) => {
        const url = safeUrl(x.url);
        const date = x.date ? ` <span class="date">(${esc(x.date_kind === "effective" ? (s.effective || "w.e.f.") : (s.checked || "checked"))} ${esc(x.date)})</span>` : "";
        return `<li>${url ? `<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(x.title)}</a>` : esc(x.title)}${date}</li>`;
      }).join("")}</ol></div>` : "";
      const actions = (d.actions || []).map((a) => { const url = safeUrl(a.url); return url ? `<a class="action" href="${esc(url)}" ${url.startsWith("tel:") ? "" : 'target="_blank" rel="noopener noreferrer"'}>${esc(a.label)}</a>` : ""; }).join("");
      const last = idx === this.state.messages.length - 1;
      const ups = last && (d.follow_ups || []).length ? `<p class="chips-label" style="margin-top:10px">${esc(s.follow_ups)}</p><div class="chips">${d.follow_ups.map((q, i) => `<button class="chip" type="button" data-ask="${esc(q)}" data-key="fu${i}">${esc(q)}</button>`).join("")}</div>` : "";
      return `<div class="msg bot" lang="${LANG_TAG[d.language] || "en"}">${markdown(d.answer, src)}${actions ? `<div class="actions">${actions}</div>` : ""}${sources}${ups}${this.feedbackHtml(m)}</div>`;
    }

    feedbackHtml(m) {
      const s = this.s;
      const id = m.data && m.data.message_id;
      if (!id || this.cfg.features?.feedback === false || !["answered", "not_found", "unverified"].includes(m.data.status)) return "";
      const fb = m.feedback;
      if (fb && fb.sent) return `<div class="feedback" role="status">${esc(s.thanks)}</div>`;
      const yes = fb && fb.helpful === true, no = fb && fb.helpful === false;
      const voted = yes || no;
      const ph = yes ? (s.comment_placeholder_yes || s.comment_placeholder) : s.comment_placeholder;
      return `<div class="feedback"><span>${esc(s.helpful)}</span>
        <button type="button" data-fb="1" data-mid="${id}" data-key="fby${id}" aria-pressed="${yes}">👍 ${esc(s.yes)}</button>
        <button type="button" data-fb="0" data-mid="${id}" data-key="fbn${id}" aria-pressed="${no}">👎 ${esc(s.no)}</button>
        ${voted ? `<form data-act="fb-comment" data-mid="${id}" data-helpful="${yes ? 1 : 0}"><label class="sr" for="fbc${id}">${esc(ph)}</label>
          <textarea id="fbc${id}" data-key="fbc${id}" maxlength="500" placeholder="${esc(ph)}"></textarea>
          <button type="submit" data-key="fbs${id}">${esc(s.submit)}</button></form>` : ""}</div>`;
    }

    searchbarHtml() {
      const s = this.s;
      const st = this.state;
      const lastUser = [...st.messages].reverse().find((m) => m.role === "user");
      const lastBot = st.messages[st.messages.length - 1];
      const showing = this.resultsOpen && lastUser && lastBot && lastBot.role === "bot";
      return `<div class="bar-wrap">
        <form class="bar" role="search" data-act="submit">
          <label class="sr" for="au-q">${esc(s.placeholder)}</label>
          <input id="au-q" data-key="input" type="search" maxlength="${this.cfg.limits?.max_chars || 1500}" placeholder="${esc(s.placeholder)}" autocomplete="off">
          ${this.micHtml()}
          <button class="send" type="submit" data-key="send" aria-label="${esc(s.send)}" ${this.busy ? "disabled" : ""}>${ICON.search}</button>
        </form>
        <div class="results" id="au-results" role="region" aria-label="${esc(s.title)}" ${showing ? "" : "hidden"}>
          ${showing ? `<div class="results-head"><p class="q">${esc(lastUser.text)}</p>
            <button class="icon-btn" type="button" data-act="close" data-key="rclose" aria-label="${esc(s.close)}">${ICON.close}</button></div>
            ${this.botHtml(lastBot, st.messages.length - 1)}
            <div class="results-foot">${this.hasChat() ? `<button class="chip primary" type="button" data-act="to-chat" data-key="tochat">${esc(s.continue_chat || s.open)}</button>` : ""}</div>
            <p class="disclaimer" style="padding:8px 0 0">${esc(s.disclaimer || "")}</p>` : ""}
        </div></div>`;
    }

    hasChat() { return [...instances].some((w) => w !== this && w.mode === "chat" && w.storeKey === this.storeKey); }

    // Esc closes the panel / results; on phones (full-screen panel = modal) Tab stays inside the panel
    onKey(e) {
      const r = this.root;
      if (e.key === "Escape" && (this.isOpen || this.resultsOpen)) { e.preventDefault(); this.close(); return; }
      if (e.key === "Tab" && this.isOpen && window.matchMedia("(max-width: 600px)").matches) {
        const f = [...r.querySelectorAll(".panel button, .panel textarea, .panel select, .panel a[href], .panel [tabindex='0']")].filter((x) => !x.disabled);
        if (!f.length) return;
        const first = f[0], last = f[f.length - 1];
        if (e.shiftKey && r.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && r.activeElement === last) { e.preventDefault(); first.focus(); }
      }
    }

    bind() {
      const r = this.root;
      r.querySelectorAll("[data-act]").forEach((el) => {
        const act = el.dataset.act;
        if (el.tagName === "FORM") {
          el.addEventListener("submit", (e) => {
            e.preventDefault();
            if (act === "submit") { const inp = el.querySelector("textarea, input"); const v = inp.value; inp.value = ""; this.ask(v); }
            if (act === "fb-comment") this.sendFeedback(Number(el.dataset.mid), el.dataset.helpful === "1", el.querySelector("textarea").value.trim());
          });
          return;
        }
        el.addEventListener("click", () => {
          if (act === "open") this.open();
          else if (act === "close") this.close();
          else if (act === "new") this.newChat();
          else if (act === "mic") this.toggleVoice();
          else if (act === "speak") this.toggleSpeak();
          else if (act === "j-back") { this.journey.step--; this.render(); this.focusFirst(".journey .chip"); }
          else if (act === "j-cancel") { this.journey = null; this.render(); }
          else if (act === "to-chat") { const chat = [...instances].find((w) => w.mode === "chat" && w.storeKey === this.storeKey); this.closeResults(); chat && chat.open(); }
        });
      });
      r.querySelectorAll("[data-ask]").forEach((el) => el.addEventListener("click", () => this.ask(el.dataset.ask)));
      r.querySelectorAll("[data-journey]").forEach((el) => el.addEventListener("click", () => this.startJourney(el.dataset.journey)));
      r.querySelectorAll("[data-opt]").forEach((el) => el.addEventListener("click", () => {
        const j = this.journey;
        const st = j.def.steps[j.step];
        j.values[st.slot] = st.options[Number(el.dataset.opt)].value;
        if (j.step + 1 < j.def.steps.length) { j.step++; this.render(); this.focusFirst(".journey .chip"); }
        else this.ask(fill(j.def.ask, j.values));
      }));
      r.querySelectorAll("[data-fb]").forEach((el) => el.addEventListener("click", () => {
        // record the vote now (one record per answer - a new vote replaces it), then offer an optional comment
        const mid = Number(el.dataset.mid);
        const helpful = el.dataset.fb === "1";
        const st = this.state;
        const m = st.messages.find((x) => x.data && x.data.message_id === mid);
        if (m) { m.feedback = { helpful, sent: false }; this.state = st; }
        this.sendFeedback(mid, helpful, null);
        this.focusFirst(`#fbc${mid}`);
      }));
      const lang = r.querySelector("#au-lang");
      if (lang) lang.addEventListener("change", () => this.setLanguage(lang.value));
      const ta = r.querySelector(".composer textarea");
      if (ta) {
        ta.addEventListener("keydown", (e) => {
          if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); r.querySelector(".composer").requestSubmit(); }
        });
        ta.addEventListener("input", () => { ta.style.height = "auto"; ta.style.height = Math.min(ta.scrollHeight, 120) + "px"; });
      }
    }
  }

  AUAssistant.version = VERSION;
  AUAssistant.markdown = markdown;            // exposed for tests
  AUAssistant.speechPieces = speechPieces;
  customElements.define("au-assistant", AUAssistant);
})();