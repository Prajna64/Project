# Feature 3: Payment - Requirements

**Status: approved for coding on 2026-12-26.**

## Goal
A customer pays for a saved order using Razorpay test mode. The server checks with Razorpay that the payment is real, then marks the order as "paid".

## User stories
- **US1:** As a customer, I pay on my phone so that I do not wait at the billing counter.
- **US2:** As a customer, I can try again if a payment fails so that I do not have to order again.
- **US3:** As a customer, if my internet stops after I pay, my payment is still found so that I do not pay twice.
- **US4:** As the restaurant, only payments checked by our server count, so that nobody can fake a payment.

## Inputs
| Input | Where it comes from |
|---|---|
| Order and total | Our database, never the phone |
| Razorpay payment id, order id and signature | Razorpay, sent through the customer's phone; not trusted until checked |
| Payment status and amount | Razorpay, asked directly by our server |
| Razorpay Key Id and Key Secret | The `.env` file |

## Outputs
- A "Pay" button with the total on the order page
- The Razorpay payment window
- An order marked "paid", with its Razorpay payment id saved
- Clear messages for a failed, closed or unconfirmed payment

## Rules
- The amount always comes from the saved order. An amount sent by the phone is ignored.
- An order becomes "paid" only when Razorpay's signature is correct, or our server finds the payment itself, **and** Razorpay says it is captured (money taken) for the exact amount in INR.
- The Key Secret stays on the server. It is never sent to the phone, shown in a message or committed to Git.
- Only test keys (starting with `rzp_test_`) are accepted, so real money cannot be taken by mistake.
- One order has only one Razorpay order, even after a double tap or a retry. Razorpay does not take a second payment for a paid order.
- A payment cannot be started if an item is sold out, or more than 30 minutes after the order was confirmed.
- If the customer has already paid, the payment is accepted even if the time limit passed or an item sold out meanwhile.
- A paid order never goes back to "pending payment".
- Card and UPI details are entered only in Razorpay's window. We never see or save them.

## Acceptance criteria
- [x] **AC1:** An unpaid order shows a Pay button with the correct total. A paid order does not.
- [x] **AC2:** The amount sent to Razorpay is the saved total in paise. An amount from the phone is ignored.
- [x] **AC3:** After a verified payment, the order is "paid" and the payment id is saved.
- [x] **AC4:** A wrong or missing signature is refused, and the order stays unpaid.
- [x] **AC5:** A payment with the wrong amount, for another order, or not captured does not make the order paid.
- [x] **AC6:** After a failed payment or a closed window, the customer sees a message and can try again.
- [x] **AC7:** Double taps and repeated confirmations create one Razorpay order and one saved payment.
- [x] **AC8:** If the phone loses internet after paying, opening the order page again finds the payment.
- [x] **AC9:** If Razorpay cannot be reached, the customer sees a clear message and the order is safe.
- [x] **AC10:** If the keys are missing or are not test keys, payment is refused with a clear message, and the menu and cart still work.
- [x] **AC11:** The Key Secret never appears in a page, a server reply or Git.
- [x] **AC12:** A wrong order link gives "not found" and creates no payment.
- [x] **AC13:** The order page works on a 360 px wide phone with no sideways scrolling.
- [x] **AC14:** If an item is sold out, payment does not start and the message names the item.
- [x] **AC15:** Payment cannot be started after 30 minutes, but a payment already made is still accepted.

## Not in this feature
Token, kitchen dashboard, real payments, cash payments, webhook, refunds from our app, and receipts by SMS or email.

## Decisions
1. **Razorpay account:** the user adds the test keys to `.env` after the whole project is complete. Until then, payment is tested only with a fake Razorpay.
2. **Item sold out before payment:** the payment is not started. The customer starts a new order.
3. **Time limit:** a payment can be started up to 30 minutes after the order was confirmed.
4. **Paying at the counter:** not in this version. Payment is online only.
5. **Webhook** (a message sent directly from Razorpay to our server): later, when the app has a public web address. Until then, a customer who closes the page after paying must open the order page again to update it.
