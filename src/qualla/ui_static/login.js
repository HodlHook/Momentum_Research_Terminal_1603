const form = document.querySelector("#loginForm");
const password = document.querySelector("#password");
const error = document.querySelector("#loginError");
const submit = document.querySelector("#loginSubmit");

function safeNextPath() {
  const value = new URLSearchParams(window.location.search).get("next") || "/";
  return value.startsWith("/") && !value.startsWith("//") ? value : "/";
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  error.textContent = "";
  submit.disabled = true;
  submit.firstChild.textContent = "Checking access ";
  try {
    const response = await fetch("/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ password: password.value }),
    });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "Could not sign in.");
    window.location.assign(safeNextPath());
  } catch (reason) {
    error.textContent = reason.message || "Could not sign in.";
    password.select();
    submit.disabled = false;
    submit.firstChild.textContent = "Open terminal ";
  }
});
