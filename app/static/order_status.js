// Paid order page: shows the kitchen's progress without a refresh.

const kitchenStatus = document.getElementById("kitchen-status");

async function updateKitchenStatus() {
  try {
    const result = await getJson(kitchenStatus.dataset.url);
    if (result.ok && kitchenStatus.dataset.status !== result.body.status) {
      kitchenStatus.dataset.status = result.body.status;
      kitchenStatus.textContent = result.body.message;
    }
  } catch {
    // No internet for a moment. The next check tries again.
  }
  waitForNextCheck();
}

function waitForNextCheck() {
  if (kitchenStatus.dataset.status !== "collected") setTimeout(updateKitchenStatus, 5000);
}

waitForNextCheck();
