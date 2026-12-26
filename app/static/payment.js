// Order page: opens the Razorpay window and asks our server to check the payment.
// Only the server decides if an order is paid. This file only shows the result.

const paymentBox = document.getElementById("payment");
const payButton = document.getElementById("pay-button");
const checkButton = document.getElementById("check-button");
const paymentMessage = document.getElementById("payment-message");
const paymentUrl = paymentBox.dataset.url;
const NOT_CHECKED = "We could not check your payment. Please do not pay again. Check your internet and tap Check payment.";
const PROCESSING = "Your payment is being processed. Please do not pay again. Tap Check payment after a minute.";

// Shows a message and one button: "pay", "check" or none.
function show(message, button) {
  paymentMessage.textContent = message;
  paymentMessage.hidden = !message;
  payButton.hidden = button !== "pay";
  checkButton.hidden = button !== "check";
}

function showStatus(status, pendingMessage) {
  if (status === "paid") {
    show("Payment received.", "");
    window.location.reload(); // the server now shows the paid page
  } else if (status === "processing") {
    show(PROCESSING, "check");
  } else {
    show(pendingMessage, "pay");
  }
}

// Asks the server for the real payment status.
async function checkPayment(pendingMessage) {
  show("Checking your payment. Please do not pay again.", "");
  try {
    const result = await postJson(`${paymentUrl}/check`, {});
    if (result.ok) showStatus(result.body.status, pendingMessage);
    else show(result.body.message, "check");
  } catch {
    show(NOT_CHECKED, "check");
  }
}

async function startPayment() {
  if (!window.Razorpay) {
    show("The payment window could not load. Check your internet and refresh this page.", "pay");
    return;
  }
  show("Opening the payment window...", "");
  let result;
  try {
    result = await postJson(paymentUrl, {});
  } catch {
    show("We could not reach the restaurant. Your order is safe. Please try again.", "pay");
    return;
  }
  if (result.ok) {
    openRazorpay(result.body);
  } else if (result.body.status) {
    showStatus(result.body.status); // already paid, or being processed
  } else {
    show(result.body.message, "pay");
  }
}

function openRazorpay(payment) {
  let hasFailed = false;
  const razorpayWindow = new window.Razorpay({
    key: payment.key_id,
    order_id: payment.razorpay_order_id,
    amount: payment.amount,
    currency: payment.currency,
    name: paymentBox.dataset.restaurant,
    handler: verifyPayment,
    modal: {
      // Runs when the customer closes the window. They may still have paid, so check first.
      ondismiss: () => checkPayment(
        hasFailed ? "The payment failed. You can try again." : "The payment was not completed. You can try again."
      ),
    },
  });
  // After a failure the window stays open, so the customer can try another way to pay.
  razorpayWindow.on("payment.failed", () => { hasFailed = true; });
  razorpayWindow.open();
}

async function verifyPayment(response) {
  show("Checking your payment. Please do not pay again.", "");
  try {
    const result = await postJson(`${paymentUrl}/verify`, {
      razorpay_payment_id: response.razorpay_payment_id,
      razorpay_order_id: response.razorpay_order_id,
      razorpay_signature: response.razorpay_signature,
    });
    if (result.ok) showStatus(result.body.status);
    else show(`${result.body.message} Please do not pay again. Tap Check payment.`, "check");
  } catch {
    show(NOT_CHECKED, "check");
  }
}

payButton.addEventListener("click", startPayment);
checkButton.addEventListener("click", () => checkPayment("No payment was found. You can pay now."));

// The customer may have paid before the page was closed.
if (paymentBox.dataset.started === "yes") checkPayment("");
