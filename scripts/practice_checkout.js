// A pretend Razorpay window. Only scripts/practice_server.py uses this file.

window.Razorpay = class {
  constructor(options) {
    this.options = options;
    this.events = {};
  }

  on(name, action) {
    this.events[name] = action;
  }

  open() {
    this.dialog = document.createElement("dialog");
    this.dialog.innerHTML = `
      <h2>Practice payment</h2>
      <p>This is not Razorpay. No money moves.</p>
      <p id="practice-message" role="status"></p>
      <p><button type="button" class="main-button" id="practice-pay">Pay (success)</button></p>
      <p><button type="button" class="main-button" id="practice-fail">Fail the payment</button></p>
      <p><button type="button" class="main-button" id="practice-close">Close without paying</button></p>`;
    document.body.append(this.dialog);
    this.dialog.querySelector("#practice-pay").onclick = () => this.pay();
    this.dialog.querySelector("#practice-fail").onclick = () => this.fail();
    this.dialog.querySelector("#practice-close").onclick = () => this.dismiss();
    this.dialog.oncancel = () => this.dismiss(); // the Esc key
    this.dialog.showModal();
  }

  // Tells the practice server the result. Returns null if it did not work.
  async send(success) {
    try {
      const result = await postJson("/practice/pay", { order_id: this.options.order_id, success });
      if (result.ok) return result.body;
    } catch {
      // The message below covers every problem.
    }
    this.showMessage("The practice server was restarted or stopped. Close this window and start a new order.");
    return null;
  }

  async pay() {
    const result = await this.send(true);
    if (!result) return;
    this.dialog.remove();
    this.options.handler(result);
  }

  // Like the real window, it stays open so that the customer can try again.
  async fail() {
    if (!(await this.send(false))) return;
    this.events["payment.failed"]({});
    this.showMessage("The payment failed. Try again or close this window.");
  }

  dismiss() {
    this.dialog.remove();
    this.options.modal.ondismiss();
  }

  showMessage(text) {
    this.dialog.querySelector("#practice-message").textContent = text;
  }
};
