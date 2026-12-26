// Keeps the cart in the phone's browser. Used by the menu page and the cart page.
// It stores item ids and quantities, never prices: the server calculates those.

const MAX_QUANTITY = Number(document.body.dataset.maxQuantity);

// Returns { quantities: { itemId: quantity }, orderType, checkoutKey }
function loadCart() {
  const cart = { quantities: {}, orderType: "", checkoutKey: "" };
  let saved;
  try {
    saved = JSON.parse(localStorage.getItem("cart"));
  } catch {
    return cart; // the saved text is damaged, so start with an empty cart
  }
  if (!saved || typeof saved !== "object") return cart;

  for (const [id, quantity] of Object.entries(saved.quantities || {})) {
    if (Number.isInteger(quantity) && quantity >= 1 && quantity <= MAX_QUANTITY) {
      cart.quantities[id] = quantity;
    }
  }
  cart.orderType = saved.orderType || "";
  cart.checkoutKey = saved.checkoutKey || newCheckoutKey();
  return cart;
}

// Every change makes a new checkout key. The server uses the key to notice a repeated order.
function saveCart(cart) {
  cart.checkoutKey = newCheckoutKey();
  localStorage.setItem("cart", JSON.stringify(cart));
}

function newCheckoutKey() {
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  return Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
}

function changeQuantity(itemId, change) {
  const cart = loadCart();
  const quantity = Math.min((cart.quantities[itemId] || 0) + change, MAX_QUANTITY);
  if (quantity > 0) {
    cart.quantities[itemId] = quantity;
  } else {
    delete cart.quantities[itemId];
  }
  saveCart(cart);
}

function removeItem(itemId) {
  const cart = loadCart();
  delete cart.quantities[itemId];
  saveCart(cart);
}

function setOrderType(orderType) {
  const cart = loadCart();
  cart.orderType = orderType;
  saveCart(cart);
}

function clearCart() {
  localStorage.removeItem("cart");
}

function countItems(cart) {
  return Object.values(cart.quantities).reduce((sum, quantity) => sum + quantity, 0);
}

// Remembers the page of the latest order, so the customer can find the token again.
function saveLastOrder(orderUrl) {
  localStorage.setItem("lastOrder", orderUrl);
}

// Returns the link, or "" if there is none or the saved text is damaged.
function loadLastOrder() {
  const orderUrl = localStorage.getItem("lastOrder") || "";
  return /^\/orders\/[\w-]+$/.test(orderUrl) ? orderUrl : "";
}
