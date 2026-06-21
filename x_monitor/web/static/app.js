document.addEventListener("submit", async (event) => {
  const form = event.target;
  const method = form.dataset.method;
  if (!method) {
    return;
  }
  event.preventDefault();
  const body = new FormData(form);
  const response = await fetch(form.action, {
    method,
    body,
  });
  if (!response.ok) {
    const text = await response.text();
    alert(text);
    return;
  }
  window.location.reload();
});
