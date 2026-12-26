# Feature 3: Payment - Workflow

**Status: approved for coding on 2026-12-26.**

## Customer flow
```
Order page: "Pending payment", tap "Pay ₹240"
     |
     v
Our server checks the 30-minute limit and that no item
is sold out (if there is a problem: message, no payment)
     |
     v
Our server creates a Razorpay order for the saved total
(or reuses the one already created)
     |
     v
Razorpay window opens, customer pays
     |                         |
  success               failed or closed
     |                         |
     v                         v
Phone sends the ids       Message, and the customer
and signature             can tap Pay again
     |
     v
Our server checks the signature, then asks
Razorpay for the payment status and amount
     |                         |
 all correct              not correct
     |                         |
     v                         v
Order saved as "paid"     Order stays unpaid, clear message
     |
     v
Order page shows "Paid" (Feature 4 will add the token here)
```

**If the phone loses internet after paying:** when the order page opens again, it asks our server to check. Our server asks Razorpay for the payments of that order. The order page also has a "Check payment" button.

## Screens
Only the order page changes:
- **Unpaid:** items, total and a Pay button.
- **Checking:** "Checking your payment. Please do not pay again."
- **Failed or closed:** a message and the Pay button.
- **Too late or sold out:** a message and a link to start a new order.
- **Paid:** "Payment received", with no Pay button. It says that token numbers are not ready yet.

## API flow
| Method | URL | Phone sends | Result |
|---|---|---|---|
| POST | `/api/orders/<public_id>/payment` | Nothing | 200 with the Key Id, Razorpay order id and amount for the window |
| POST | `/api/orders/<public_id>/payment/verify` | Payment id, Razorpay order id and signature | 200 with `paid`, or `processing` if Razorpay has not finished |
| POST | `/api/orders/<public_id>/payment/check` | Nothing | 200 with `paid`, `processing` or `pending_payment` |

Errors, each with a message:
- 400: wrong or missing payment data
- 404: unknown order
- 409: starting a payment for an order that is already paid, is being processed, is older than 30 minutes, or has a sold-out item
- 502: Razorpay cannot be reached or gives an error
- 503: the keys are missing or are not test keys

Repeating "verify" for a paid order returns 200 and changes nothing.

## How the server checks a payment
1. It reads the Razorpay order id from **our database**, not from the phone.
2. It calculates HMAC-SHA256 of `razorpay_order_id|razorpay_payment_id` with the Key Secret. Only Razorpay and our server know this secret, so a matching signature proves the message came from Razorpay.
3. It asks Razorpay for the payments of this order. One must be `captured`, in INR, for exactly our total.
4. It saves the payment id and the "paid" status together.

"Check payment" skips step 2, because the answer comes directly from Razorpay and not through the phone.

We ask Razorpay to capture payments automatically. If a payment is still only `authorized`, the status is `processing`: the order stays unpaid and the customer is told not to pay again and to check soon. If the bank answers more than 30 minutes late, Razorpay returns the money to the customer.

## Database flow
A new `payments` table is added. The `orders` table keeps its columns, so existing data is safe.

**payments**
| Column | Type | Notes |
|---|---|---|
| id | INTEGER | Primary key |
| order_id | INTEGER | Links to `orders.id`; unique, so one row per order |
| razorpay_order_id | TEXT | Unique |
| razorpay_payment_id | TEXT | Unique; empty until paid |
| amount_paise | INTEGER | Copy of the order total |
| created_at | TEXT | Date and time in UTC |
| paid_at | TEXT | Date and time in UTC; empty until paid |

`orders.status` changes from `pending_payment` to `paid`.

The 30 minutes are counted from `orders.created_at`. The limit and the sold-out check apply only when starting a payment, not when checking one. Before refusing an old order, the server first checks whether it was already paid.

If two taps arrive together, only one Razorpay order can be saved. Both taps then use the saved one.

## Settings and packages
- `.env`: `RAZORPAY_KEY_ID` and `RAZORPAY_KEY_SECRET`. `.env.example` gets the names only.
- Python package: `razorpay`, the official library.
- The order page loads Razorpay's `checkout.js` from Razorpay's website, so the phone and the computer both need internet.

## Razorpay documentation used
- [Checkout steps and signature](https://razorpay.com/docs/payments/payment-gateway/web-integration/standard/integration-steps)
- [Payments of an order](https://razorpay.com/docs/api/orders/fetch-payments)
- [Automatic capture](https://razorpay.com/docs/payments/payments/capture-settings)
- [API keys](https://razorpay.com/docs/payments/dashboard/account-settings/api-keys)
- [Test UPI IDs](https://razorpay.com/docs/payments/payments/test-upi-details)
