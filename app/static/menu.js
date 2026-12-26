// Menu page: the Add, + and - buttons, and the cart bar at the bottom.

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

// "pageshow" also runs when the customer comes back with the Back button.
window.addEventListener("pageshow", showMenuQuantities);
// "storage" runs when the cart changes in another tab.
window.addEventListener("storage", showMenuQuantities);
