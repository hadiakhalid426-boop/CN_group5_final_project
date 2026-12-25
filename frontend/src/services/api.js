export async function api(path, method = "GET", body) {
  const response = await fetch("/api/v1" + path, {
    method,
    credentials: "same-origin",
    headers: body ? { "Content-Type": "application/json" } : {},
    body: JSON.stringify(body),
  });
  const json = await response.json().catch(() => null);
  if (
    response.status === 401 &&
    path !== "/auth/me" &&
    location.pathname != "/login"
  )
    location.replace("/login");
  if (!response.ok || !json || json.success === false)
    throw Object.assign(
      new Error(
        json?.message ||
          JSON.stringify(json?.detail) ||
          "Check FastAPI and PostgreSQL.",
      ),
      { status: response.status },
    );
  return Object.hasOwn(json, "data") ? json.data : json;
}
