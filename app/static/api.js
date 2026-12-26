// Talks to the server. Returns { ok, status, body }. Throws an error if the network fails.
async function sendRequest(url, options) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 15000); // stop waiting after 15 seconds
  try {
    const response = await fetch(url, { ...options, signal: controller.signal });
    return { ok: response.ok, status: response.status, body: await response.json() };
  } finally {
    clearTimeout(timer);
  }
}

function getJson(url) {
  return sendRequest(url, { cache: "no-store" });
}

function postJson(url, data) {
  return sendRequest(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
}
