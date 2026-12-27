import { api, lang } from "/static/text.js";
for (const button of document.querySelectorAll("[data-role]")) button.addEventListener("click", async () => {
  const problem = document.getElementById("problem");
  button.disabled = true;
  problem.hidden = true;
  try {
    await api("session", { json: { role: button.dataset.role } });
    location.href = `/app?lang=${lang}`;
  } catch (error) {
    problem.textContent = error.message;
    problem.hidden = false;
    button.disabled = false;
  }
});
