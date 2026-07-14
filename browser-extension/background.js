const JOBMATCH_PORTS = [8765, 8766, 8767, 8768, 8769, 8770, 8771, 8772, 8773, 8774, 8775];

async function findJobMatchPort() {
  for (const port of JOBMATCH_PORTS) {
    try {
      const res = await fetch(`http://127.0.0.1:${port}/api/profile`, { method: "GET" });
      if (res.ok) return port;
    } catch (_) {
      /* try next port */
    }
  }
  return null;
}

async function postImport(port, payload) {
  const body = new URLSearchParams();
  if (payload.mode === "url") {
    body.set("url", payload.url);
    const res = await fetch(`http://127.0.0.1:${port}/api/import/url`, { method: "POST", body });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Import failed");
    return data;
  }

  const fields = [
    "job_title", "company", "jd_text", "application_url",
    "source", "source_url", "location", "salary_note", "apply_note",
  ];
  for (const key of fields) {
    if (payload[key]) body.set(key, payload[key]);
  }
  const res = await fetch(`http://127.0.0.1:${port}/api/import/payload`, { method: "POST", body });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Import failed");
  return data;
}

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (message?.type !== "JOBMATCH_IMPORT") return;

  (async () => {
    try {
      const port = await findJobMatchPort();
      if (!port) {
        throw new Error("JobMatch is not running. Start it with run.ps1 in your jobmatch folder.");
      }
      const data = await postImport(port, message.payload);
      await chrome.storage.local.set({ jobmatchPort: port, lastImport: data });
      await chrome.tabs.create({ url: `http://127.0.0.1:${port}/?imported=1` });
      sendResponse({ ok: true, data });
    } catch (err) {
      sendResponse({ ok: false, error: err.message || String(err) });
    }
  })();

  return true;
});