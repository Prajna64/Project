// Cart page: shows the cart with prices from the server, and confirms the order.

const confirmButton = document.getElementById("confirm-button");
const NETWORK_MESSAGE = "We could not reach the restaurant. Your cart is safe. Please check your internet and try again.";
let latestRefresh = 0;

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

function cartItems(cart) {
  return Object.entries(cart.quantities).map(([id, quantity]) => ({ id: Number(id), quantity }));
}

function showMessage(text, canRetry = false) {
  const message = document.getElementById("cart-message");
  message.textContent = text;
  message.hidden = !text;
  document.getElementById("retry-button").hidden = !canRetry;
}

// Asks the server for prices, then shows the cart.
async function refreshCart() {
  const thisRefresh = ++latestRefresh;
  const cart = loadCart();
  const isEmpty = countItems(cart) === 0;
  showMessage("");
  confirmButton.disabled = true; // until the server has checked the cart
  confirmButton.textContent = "Confirm order";
  document.getElementById("cart-empty").hidden = !isEmpty;
  if (isEmpty) {
    document.getElementById("cart-content").hidden = true;
    return;
  }

  let result;
  try {
    result = await postJson("/api/cart", { items: cartItems(cart) });
  } catch {
    if (thisRefresh === latestRefresh) showMessage(NETWORK_MESSAGE, true);
    return;
  }
  // After quick taps, an old answer can arrive late. Show only the newest one.
  if (thisRefresh !== latestRefresh) return;
  if (!result.ok) {
    showMessage(result.body.message, true);
    return;
  }
  showCart(cart, result.body);
}

function showCart(cart, priced) {
  document.getElementById("cart-lines").replaceChildren(...priced.lines.map(createLine));
  document.getElementById("cart-total").textContent = priced.total;
  for (const radio of document.getElementsByName("order-type")) {
    radio.checked = radio.value === cart.orderType;
  }
  document.getElementById("cart-content").hidden = false;

  const hasProblem = priced.lines.some((line) => line.problem);
  confirmButton.disabled = hasProblem;
  if (hasProblem) showMessage("Please remove the items that cannot be ordered.");
}

// textContent shows names as plain text, so a name can never run as code.
function createLine(line) {
  const row = document.getElementById("line-template").content.cloneNode(true);
  row.querySelector(".line-name").textContent = line.name;
  row.querySelector(".line-price").textContent = line.problem ? "" : `${line.unit_price} each`;
  row.querySelector(".line-problem").textContent = line.problem || "";
  row.querySelector(".line-total").textContent = line.problem ? "" : line.line_total;
  row.querySelector(".stepper").hidden = Boolean(line.problem);
  row.querySelector(".count").textContent = line.quantity;

  const setUp = (selector, label, action) => {
    const button = row.querySelector(selector);
    button.setAttribute("aria-label", `${label} ${line.name}`);
    button.addEventListener("click", () => {
      action();
      refreshCart();
    });
    return button;
  };
  setUp(".minus", "Remove one", () => changeQuantity(line.id, -1));
  setUp(".plus", "Add one more", () => changeQuantity(line.id, 1)).disabled = line.quantity >= MAX_QUANTITY;
  setUp(".remove-button", "Remove", () => removeItem(line.id));
  return row;
}

async function confirmOrder() {
  const cart = loadCart();
  if (!cart.orderType) {
    showMessage("Please choose Eat here or Takeaway.");
    return;
  }
  showMessage("");
  setBusy(true);

  let result;
  try {
    result = await postJson("/api/orders", {
      items: cartItems(cart),
      order_type: cart.orderType,
      checkout_key: cart.checkoutKey,
    });
  } catch {
    // The same checkout key is sent next time, so trying again cannot create a second order.
    setBusy(false);
    showMessage(NETWORK_MESSAGE);
    return;
  }
  if (result.ok) {
    clearCart();
    window.location.href = result.body.order_url;
    return;
  }
  setBusy(false);
  await refreshCart(); // shows which item has the problem
  showMessage(result.body.message);
}

// While the order is being saved, nothing on the page can be changed.
function setBusy(isBusy) {
  confirmButton.textContent = isBusy ? "Saving your order..." : "Confirm order";
  document.getElementById("cart-content").inert = isBusy;
  confirmButton.disabled = isBusy;
}

confirmButton.addEventListener("click", confirmOrder);
document.getElementById("retry-button").addEventListener("click", refreshCart);
for (const radio of document.getElementsByName("order-type")) {
  radio.addEventListener("change", () => {
    setOrderType(radio.value);
    showMessage("");
  });
}

// "pageshow" also runs when the customer comes back with the Back button.
window.addEventListener("pageshow", () => {
  setBusy(false);
  refreshCart();
});
// "storage" runs when the cart changes in another tab.
window.addEventListener("storage", refreshCart);
