const store = window.localStorage;

// Every visit or refresh starts at the login page, so a saved sign-in is cleared when the page loads.
// Signing in still works for the whole time the page stays open.
store.removeItem("faq-account");

export const auth = {
  get: () => JSON.parse(store.getItem("faq-account") ?? "null"),
  set: (account) => (account ? store.setItem("faq-account", JSON.stringify(account)) : store.removeItem("faq-account")),
};

export async function api(path, { method = "GET", body, token, form, raw } = {}) {
  const headers = {};
  if (body) headers["Content-Type"] = "application/json";
  if (token) headers["X-Admin-Token"] = token;
  const account = auth.get();
  if (account && !token) headers.Authorization = `Bearer ${account.token}`;
  const response = await fetch(`/api${path}`, {
    method,
    headers,
    body: form ?? (body ? JSON.stringify(body) : undefined),
  });
  if (raw && response.ok) return response.blob();
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = typeof data?.detail === "string" ? data.detail : "Please check what you entered and try again.";
    throw new Error(detail);
  }
  return data;
}
