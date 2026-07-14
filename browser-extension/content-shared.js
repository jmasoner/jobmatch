(function () {
  const BTN_ID = "jobmatch-apply-btn";

  function removeButton() {
    const existing = document.getElementById(BTN_ID);
    if (existing) existing.remove();
  }

  function setButtonState(state, message) {
    const btn = document.getElementById(BTN_ID);
    if (!btn) return;
    btn.disabled = state === "loading";
    btn.dataset.state = state;
    if (state === "loading") {
      btn.textContent = "Sending to JobMatch…";
    } else if (state === "error") {
      btn.textContent = "Apply via JobMatch";
      btn.title = message || "Import failed";
    } else {
      btn.textContent = "Apply via JobMatch";
      btn.title = "Send this job to your local JobMatch app";
    }
  }

  function injectButton(onClick) {
    removeButton();
    const btn = document.createElement("button");
    btn.id = BTN_ID;
    btn.type = "button";
    btn.className = "jobmatch-apply-btn";
    btn.textContent = "Apply via JobMatch";
    btn.title = "Send this job to your local JobMatch app";
    btn.addEventListener("click", async () => {
      setButtonState("loading");
      try {
        const payload = await onClick();
        chrome.runtime.sendMessage({ type: "JOBMATCH_IMPORT", payload }, (response) => {
          if (chrome.runtime.lastError) {
            setButtonState("error", chrome.runtime.lastError.message);
            alert(chrome.runtime.lastError.message);
            return;
          }
          if (!response?.ok) {
            setButtonState("error", response?.error);
            alert(response?.error || "Import failed");
            return;
          }
          setButtonState("ready");
        });
      } catch (err) {
        setButtonState("error", err.message);
        alert(err.message || "Could not read this job page.");
      }
    });
    document.documentElement.appendChild(btn);
  }

  window.JobMatchExtension = {
    injectButton,
    removeButton,
    setButtonState,
  };
})();