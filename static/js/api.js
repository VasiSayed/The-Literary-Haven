// ✅ Universal API Request Helper
export async function apiRequest(url, method = "GET", data = null) {
  const token = localStorage.getItem("access_token");

  const headers = {
    "Content-Type": "application/json",
  };

  // ✅ If logged in — include Authorization header
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const options = {
    method: method,
    headers: headers,
  };

  if (data) {
    options.body = JSON.stringify(data);
  }

  const response = await fetch(url, options);

  // ✅ Check for invalid/expired access token
  if (response.status === 401 && token) {
    console.warn("⚠ Access token expired. Attempting refresh...");

    const refreshToken = localStorage.getItem("refresh_token");
    if (refreshToken) {
      await refreshAccessToken();
      return apiRequest(url, method, data); // retry
    }
  }

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || "API request failed");
  }

  // ✅ Return JSON or blank (delete)
  return response.status === 204 ? {} : await response.json();
}

// ✅ Refresh Token Helper
async function refreshAccessToken() {
  const refresh_token = localStorage.getItem("refresh_token");
  if (!refresh_token) return;

  const res = await fetch("/api/auth/token/refresh/", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ refresh: refresh_token }),
  });

  if (res.ok) {
    const data = await res.json();
    localStorage.setItem("access_token", data.access);
    console.log("✅ Token refreshed");
  } else {
    console.error("❌ Refresh token expired!");
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
  }
}
