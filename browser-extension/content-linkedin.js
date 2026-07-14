(function () {
  function getLinkedInJobUrl() {
    const url = new URL(window.location.href);

    const currentId = url.searchParams.get("currentJobId");
    if (currentId && /^\d+$/.test(currentId)) {
      return `https://www.linkedin.com/jobs/view/${currentId}/`;
    }

    const pathMatch = url.pathname.match(/\/jobs\/view\/(?:[^/]+-)?(\d+)/i);
    if (pathMatch) {
      return `https://www.linkedin.com/jobs/view/${pathMatch[1]}/`;
    }

    const activeCard = document.querySelector(
      ".jobs-search__job-details, .job-details, [data-job-id], .scaffold-layout__detail"
    );
    const jobIdEl = document.querySelector("[data-job-id], [data-occludable-job-id]");
    const jobId = jobIdEl?.getAttribute("data-job-id") || jobIdEl?.getAttribute("data-occludable-job-id");
    if (jobId && /^\d+$/.test(jobId)) {
      return `https://www.linkedin.com/jobs/view/${jobId}/`;
    }

    const selected = document.querySelector(".job-card-container--selected, .jobs-search-results__list-item--active");
    const link = selected?.querySelector("a[href*='/jobs/view/']");
    if (link?.href) {
      const m = link.href.match(/(\d{5,})/);
      if (m) return `https://www.linkedin.com/jobs/view/${m[1]}/`;
    }

    if (activeCard) {
      const viewLink = document.querySelector("a[href*='/jobs/view/']");
      if (viewLink?.href) {
        const m = viewLink.href.match(/(\d{5,})/);
        if (m) return `https://www.linkedin.com/jobs/view/${m[1]}/`;
      }
    }

    throw new Error("Select a job listing first, then click Apply via JobMatch.");
  }

  function shouldShow() {
    return window.location.hostname.includes("linkedin.com")
      && window.location.pathname.startsWith("/jobs");
  }

  function mount() {
    if (!shouldShow()) {
      window.JobMatchExtension?.removeButton();
      return;
    }
    window.JobMatchExtension.injectButton(async () => {
      const jobUrl = getLinkedInJobUrl();
      return { mode: "url", url: jobUrl };
    });
  }

  mount();

  let timer = null;
  const observer = new MutationObserver(() => {
    clearTimeout(timer);
    timer = setTimeout(mount, 600);
  });
  observer.observe(document.documentElement, { childList: true, subtree: true });

  window.addEventListener("popstate", mount);
  window.addEventListener("hashchange", mount);
})();