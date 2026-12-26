// Menu page: the Add, + and - buttons, the cart bar at the bottom,
// and the link to the latest order.

function showMenuQuantities() {
  const cart = loadCart();
  for (const box of document.querySelectorAll(".quantity")) {
    const quantity = cart.quantities[box.dataset.itemId] || 0;
    box.querySelector(".add-button").hidden = quantity > 0;
    box.querySelector(".stepper").hidden = quantity === 0;
    box.querySelector(".count").textContent = quantity;
    box.querySelector(".plus").disabled = quantity >= MAX_QUANTITY;
  }

  const count = countItems(cart);
  document.getElementById("cart-bar").hidden = count === 0;
  document.getElementById("cart-count").textContent = count === 1 ? "1 item" : `${count} items`;
}

for (const box of document.querySelectorAll(".quantity")) {
  const change = (amount) => {
    changeQuantity(box.dataset.itemId, amount);
    showMenuQuantities();
  };
  box.querySelector(".add-button").addEventListener("click", () => change(1));
  box.querySelector(".plus").addEventListener("click", () => change(1));
  box.querySelector(".minus").addEventListener("click", () => change(-1));
}

function showLastOrder() {
  const orderUrl = loadLastOrder();
  const link = document.getElementById("last-order");
  link.hidden = !orderUrl;
  if (orderUrl) link.href = orderUrl;
}

function refreshMenu() {
  showMenuQuantities();
  showLastOrder();
}

// "pageshow" also runs when the customer comes back with the Back button.
window.addEventListener("pageshow", refreshMenu);
// "storage" runs when the cart or the latest order changes in another tab.
window.addEventListener("storage", refreshMenu);
