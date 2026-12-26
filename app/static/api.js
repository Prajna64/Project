// Sends data to the server. Returns { ok, body }. Throws an error if the network fails.
async function postJson(url, data) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 15000); // stop waiting after 15 seconds
  try {
    const response = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
      signal: controller.signal,
    });
    return { ok: response.ok, body: await response.json() };
  } finally {
    clearTimeout(timer);
  }
}
