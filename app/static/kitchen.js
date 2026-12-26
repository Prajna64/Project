// Kitchen dashboard: loads the orders every 5 seconds and moves them between steps.
// The server decides which orders are shown and which changes are allowed.

const ORDERS_URL = "/api/kitchen/orders";
const REFRESH_MS = 5000;
const DOUBLE_TAP_MS = 500;
const STEPS = ["new", "preparing", "ready", "collected"];
const NEXT_BUTTON = { new: "Start preparing", preparing: "Mark ready", ready: "Collected" };

const connectionWarning = document.getElementById("connection-warning");
const kitchenMessage = document.getElementById("kitchen-message");
const soundButton = document.getElementById("sound-button");

let knownOrders = null; // ids already seen, so the sound plays once per order
let latestLoad = 0;     // number of the newest request, so an old slow reply is ignored
let lastTap = 0;
let audio = null;       // set when staff turn on the sound

// --- Drawing the orders ---

function makeElement(tag, className, text) {
  const element = document.createElement(tag);
  element.className = className;
  element.textContent = text;
  return element;
}

function makeButton(order, className, text, newStatus) {
  const button = makeElement("button", className, text);
  button.type = "button";
  button.setAttribute("aria-label", `${text}, token ${order.token}`);
  button.addEventListener("click", () => moveOrder(order, newStatus, button));
  return button;
}

function makeCard(order) {
  const card = makeElement("article", "kitchen-card", "");
  card.dataset.token = order.token;

  const top = makeElement("div", "kitchen-card-top", "");
  top.append(
    makeElement("h3", "kitchen-token", order.token),
    makeElement("strong", "kitchen-type", order.order_type),
    makeElement("span", "kitchen-time", order.paid_at),
  );
  const items = makeElement("ul", "kitchen-items", "");
  for (const item of order.items) {
    items.append(makeElement("li", "", `${item.quantity} × ${item.name}`));
  }
  card.append(top, items);

  const step = STEPS.indexOf(order.status);
  if (NEXT_BUTTON[order.status]) {
    card.append(makeButton(order, "main-button", NEXT_BUTTON[order.status], STEPS[step + 1]));
  }
  if (step > 0) card.append(makeButton(order, "undo-button", "Undo", STEPS[step - 1]));
  return card;
}

function drawGroup(status, orders) {
  const group = document.getElementById(`group-${status}`);
  const data = JSON.stringify(orders);
  if (group.dataset.shown === data) return; // nothing changed, so do not disturb the buttons
  group.dataset.shown = data;
  group.querySelector(".group-count").textContent = orders.length;
  group.querySelector(".group-empty").hidden = orders.length > 0;
  group.querySelector(".group-cards").replaceChildren(...orders.map(makeCard));
}

// --- Talking to the server ---

function goToLogin() {
  window.location.href = "/kitchen/login";
}

async function loadOrders() {
  latestLoad += 1;
  const thisLoad = latestLoad;
  let result = null;
  try {
    result = await getJson(ORDERS_URL);
  } catch {
    // The warning below is shown.
  }
  if (thisLoad !== latestLoad) return;
  if (result && result.status === 401) return goToLogin();

  const isWorking = Boolean(result && result.ok);
  connectionWarning.hidden = isWorking;
  if (!isWorking) return;

  const { orders, collected } = result.body;
  for (const status of ["new", "preparing", "ready"]) {
    drawGroup(status, orders.filter((order) => order.status === status));
  }
  drawGroup("collected", collected);
  document.getElementById("no-orders").hidden = orders.length > 0;
  announceNewOrders([...orders, ...collected]);
}

async function moveOrder(order, newStatus, button) {
  // After a tap the next card can slide under the finger. Ignore the second tap of a double tap.
  if (Date.now() - lastTap < DOUBLE_TAP_MS) return;
  lastTap = Date.now();
  button.disabled = true;
  kitchenMessage.hidden = true;
  try {
    const result = await postJson(`${ORDERS_URL}/${order.id}/status`, { from: order.status, to: newStatus });
    if (result.status === 401) return goToLogin();
    if (!result.ok) showMessage(result.body.message);
  } catch {
    showMessage(`Token ${order.token} may not be saved. Please check it and try again.`);
  }
  button.disabled = false;
  await loadOrders();
}

function showMessage(text) {
  kitchenMessage.textContent = text;
  kitchenMessage.hidden = false;
}

// --- Sound ---

function playSound() {
  if (!audio) return;
  const tone = audio.createOscillator();
  const volume = audio.createGain();
  tone.frequency.value = 880;
  volume.gain.value = 0.3;
  tone.connect(volume).connect(audio.destination);
  tone.start();
  tone.stop(audio.currentTime + 0.4);
}

function announceNewOrders(orders) {
  const hasNew = knownOrders !== null && orders.some((order) => !knownOrders.has(order.id));
  knownOrders = knownOrders || new Set();
  orders.forEach((order) => knownOrders.add(order.id));
  if (hasNew) playSound();
}

// Browsers allow sound only after a tap.
soundButton.addEventListener("click", () => {
  audio = new AudioContext();
  playSound(); // staff hear that it works
  soundButton.textContent = "Sound is on";
  soundButton.disabled = true;
});

// --- Start ---

async function keepRefreshing() {
  await loadOrders();
  setTimeout(keepRefreshing, REFRESH_MS);
}

keepRefreshing();
