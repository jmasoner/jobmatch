(function () {
  function textOf(el) {
    return (el?.textContent || "").replace(/\s+/g, " ").trim();
  }

  function firstText(selectors, root = document) {
    for (const sel of selectors) {
      const el = root.querySelector(sel);
      const value = textOf(el);
      if (value) return value;
    }
    return "";
  }

  function findDetailRoot() {
    const candidates = [
      "[class*='JobDetails']",
      "[class*='job-details']",
      "[class*='JobDetail']",
      "[data-testid*='job-detail']",
      "[class*='details-pane']",
      "[class*='DetailsPane']",
      "main section",
      "main",
      "[role='main']",
    ];
    for (const sel of candidates) {
      const el = document.querySelector(sel);
      if (el && textOf(el).length > 120) return el;
    }
    return document.body;
  }

  function extractMetaLines(root) {
    const text = textOf(root);
    const lines = [];
    const salary = text.match(/\$\d{2,3}K\s*[—–-]\s*\$\d{2,3}K/i);
    if (salary) lines.push(salary[0]);
    const location = text.match(/[A-Za-z .]+,\s*[A-Z]{2}\s*\d{5}/);
    if (location) lines.push(location[0]);
    if (/remote/i.test(text)) lines.push("Remote");
    return lines;
  }

  function extractDescription(root) {
    const selectors = [
      "[class*='description']",
      "[class*='Description']",
      "[data-testid*='description']",
      "article",
      ".job-description",
      "[class*='job-body']",
    ];
    for (const sel of selectors) {
      const el = root.querySelector(sel);
      const value = (el?.innerText || "").trim();
      if (value.length > 120) return value;
    }

    const blocks = [...root.querySelectorAll("p, li, div")]
      .map((el) => (el.innerText || "").trim())
      .filter((t) => t.length > 40)
      .filter((t) => !/unsubscribe|cookie|sign in|log in/i.test(t));
    if (blocks.length) return blocks.join("\n\n");
    return textOf(root);
  }

  function extractApplyUrl(root) {
    const links = [...root.querySelectorAll("a[href]")];
    for (const a of links) {
      const label = textOf(a).toLowerCase();
      const href = a.href || "";
      if (!href || href.includes("theladders.com/search")) continue;
      if (label.includes("apply") || /greenhouse|lever|workday|ashby/i.test(href)) {
        return href;
      }
    }
    const jobLink = document.querySelector("a[href*='/jobs/']");
    return jobLink?.href || window.location.href;
  }

  function extractTheLaddersJob() {
    const root = findDetailRoot();
    const title = firstText(
      ["h1", "h2", "[class*='job-title']", "[class*='JobTitle']", "[data-testid*='job-title']"],
      root
    );
    let company = firstText(
      [
        "[class*='company-name']",
        "[class*='CompanyName']",
        "[data-testid*='company']",
        "a[href*='/company/']",
      ],
      root
    );

    if (!company && title) {
      const headingBlock = firstText(["h1", "h2", "[class*='title']"], root);
      const nextLine = root.innerText.split("\n").map((l) => l.trim()).filter(Boolean);
      const titleIdx = nextLine.findIndex((l) => l === title || l.includes(title));
      if (titleIdx >= 0 && nextLine[titleIdx + 1]) {
        company = nextLine[titleIdx + 1].replace(/^[•·]\s*/, "");
      }
    }

    const jd_text = extractDescription(root);
    const meta = extractMetaLines(root);
    const location = meta.find((m) => /, [A-Z]{2}/.test(m)) || "";
    const salary_note = meta.find((m) => m.includes("$")) || "";
    const application_url = extractApplyUrl(root);

    if (!title || !company || jd_text.length < 50) {
      throw new Error("Open a job on TheLadders first so the full description is visible, then click Apply via JobMatch.");
    }

    return {
      mode: "payload",
      job_title: title,
      company,
      jd_text,
      application_url,
      source: "theladders",
      source_url: window.location.href,
      location,
      salary_note,
      apply_note: "Imported from TheLadders via browser extension.",
    };
  }

  function shouldShow() {
    return window.location.hostname.includes("theladders.com");
  }

  function mount() {
    if (!shouldShow()) {
      window.JobMatchExtension?.removeButton();
      return;
    }
    window.JobMatchExtension.injectButton(async () => extractTheLaddersJob());
  }

  mount();

  let timer = null;
  const observer = new MutationObserver(() => {
    clearTimeout(timer);
    timer = setTimeout(mount, 700);
  });
  observer.observe(document.documentElement, { childList: true, subtree: true });

  window.addEventListener("popstate", mount);
  window.addEventListener("hashchange", mount);
})();