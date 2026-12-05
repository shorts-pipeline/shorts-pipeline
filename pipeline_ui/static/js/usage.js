// usage.js — local-only usability metrics: which controls get used, which never do.
// Events are batched and POSTed to /api/ui/event, which appends to logs/ui_usage.jsonl.
// Summarize with: .\.venv\Scripts\python.exe scripts\ui_usage_report.py
// Only control identity + checkbox/select state is recorded; typed text is never captured.

(function () {
  const FLUSH_MS = 5000;
  const MAX_QUEUE = 200;
  const SESSION = Math.random().toString(36).slice(2, 10);
  let queue = [];

  function controlName(node) {
    if (node.id) return '#' + node.id;
    for (const a of ['data-app-tab', 'data-workflow', 'data-produce-subtab', 'data-library-tab']) {
      if (node.hasAttribute(a)) return a.replace('data-', '') + '=' + node.getAttribute(a);
    }
    if (node.name) return 'name=' + node.name;
    const text = (node.textContent || node.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ');
    return (node.tagName.toLowerCase() + ':' + text).slice(0, 60);
  }

  function context() {
    const panel = document.querySelector('.app-panel:not(.hidden)');
    return {
      view: panel ? panel.id.replace('panel-', '') : '',
      workflow: window.__workflow || ''
    };
  }

  function record(kind, control, extra) {
    queue.push(Object.assign({ t: new Date().toISOString(), s: SESSION, kind, control }, context(), extra || {}));
    if (queue.length >= MAX_QUEUE) flush();
  }

  function flush(useBeacon) {
    if (!queue.length) return;
    const body = JSON.stringify({ events: queue });
    queue = [];
    try {
      if (useBeacon && navigator.sendBeacon) {
        navigator.sendBeacon('/api/ui/event', new Blob([body], { type: 'application/json' }));
      } else {
        fetch('/api/ui/event', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body, keepalive: true }).catch(() => {});
      }
    } catch (e) { /* metrics must never break the UI */ }
  }

  document.addEventListener('click', (e) => {
    const node = e.target.closest && e.target.closest('button, a, summary, [role="tab"], select');
    if (node) record('click', controlName(node));
  }, true);

  document.addEventListener('change', (e) => {
    const n = e.target;
    if (!n || !n.tagName) return;
    if (n.type === 'checkbox') record('toggle', controlName(n), { value: n.checked });
    else if (n.tagName === 'SELECT') record('select', controlName(n), { value: String(n.value).slice(0, 60) });
    else if (n.tagName === 'INPUT' || n.tagName === 'TEXTAREA') record('edit', controlName(n));
  }, true);

  setInterval(() => flush(false), FLUSH_MS);
  window.addEventListener('pagehide', () => flush(true));
  document.addEventListener('visibilitychange', () => { if (document.hidden) flush(true); });
  record('page_load', 'page');
})();
