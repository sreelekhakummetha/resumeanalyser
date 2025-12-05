document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("resume-form");
  const resumeInput = document.getElementById("resume");
  const fileLabelText = document.getElementById("file-label-text");
  const statusEl = document.getElementById("status");
  const resultEl = document.getElementById("result");
  const submitBtn = form.querySelector("button[type='submit']");

  resumeInput.addEventListener("change", () => {
    if (resumeInput.files && resumeInput.files[0]) {
      fileLabelText.textContent = resumeInput.files[0].name;
    } else {
      fileLabelText.textContent = "Choose PDF resume";
    }
  });

  function setStatus(message, type = "info") {
    statusEl.textContent = message;
    statusEl.classList.remove("hidden", "error", "success");
    if (type === "error") statusEl.classList.add("error");
    if (type === "success") statusEl.classList.add("success");
  }

  function clearStatus() {
    statusEl.textContent = "";
    statusEl.classList.add("hidden");
    statusEl.classList.remove("error", "success");
  }

  function renderList(items) {
    if (!items || items.length === 0) {
      return '<p class="placeholder">No items found.</p>';
    }
    return `
      <ul class="result-list">
        ${items.map((i) => `<li>${i}</li>`).join("")}
      </ul>
    `;
  }

  function renderTags(items) {
    if (!items || items.length === 0)
      return '<p class="placeholder">No skills detected.</p>';
    return `
      <div class="tag-list">
        ${items.map((i) => `<span class="tag">${i}</span>`).join("")}
      </div>
    `;
  }

  function renderResult(data) {
    const { domain, skills, strengths, weaknesses, suggestions } = data;
    const techSkills = (skills && skills.technical_skills) || [];
    const softSkills = (skills && skills.soft_skills) || [];
    const tools = (skills && skills.tools_and_technologies) || [];

    resultEl.innerHTML = `
      <div class="result-section">
        <h3>Domain Classification</h3>
        <span class="badge">${domain || "Unknown"}</span>
      </div>

      <div class="result-section">
        <h3>Skills Overview</h3>
        <p class="subtitle">Technical Skills</p>
        ${renderTags(techSkills)}

        <p class="subtitle" style="margin-top:10px;">Soft Skills</p>
        ${renderTags(softSkills)}

        <p class="subtitle" style="margin-top:10px;">Tools & Technologies</p>
        ${renderTags(tools)}
      </div>

      <div class="result-section">
        <h3>Strengths</h3>
        ${renderList(strengths)}
      </div>

      <div class="result-section">
        <h3>Weaknesses / Gaps</h3>
        ${renderList(weaknesses)}
      </div>

      <div class="result-section">
        <h3>Suggested Improvements</h3>
        ${renderList(suggestions)}
      </div>
    `;
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearStatus();

    if (!resumeInput.files || !resumeInput.files[0]) {
      setStatus("Please select a PDF resume first.", "error");
      return;
    }

    const formData = new FormData(form);
    submitBtn.disabled = true;
    setStatus("Analyzing resume with AI. This may take a few seconds...", "info");

    try {
      const response = await fetch("/analyze", {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        const errData = await response.json().catch(() => ({}));
        const message = errData.error || "An error occurred while analyzing the resume.";
        setStatus(message, "error");
        return;
      }

      const data = await response.json();
      if (!data.success) {
        setStatus(data.error || "Analysis failed.", "error");
        return;
      }

      renderResult(data.analysis);
      setStatus("Analysis complete.", "success");
    } catch (err) {
      console.error(err);
      setStatus("Network error. Please try again.", "error");
    } finally {
      submitBtn.disabled = false;
    }
  });
});
