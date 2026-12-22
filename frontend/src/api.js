export const getToken = () => sessionStorage.getItem("token");

export function signOut() {
  sessionStorage.removeItem("token");
  window.location.assign("/");
}

// Every request to the backend goes through here.
export async function api(path, { method = "GET", json, body } = {}) {
  const headers = {};
  if (getToken()) headers.Authorization = `Bearer ${getToken()}`;
  if (json) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(json);
  }

  const response = await fetch(`/api${path}`, { method, headers, body });
  if (response.status === 401 && path !== "/login") signOut();

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const message = typeof data?.detail === "string" ? data.detail : "Something went wrong. Please try again.";
    throw new Error(message);
  }
  return data;
}