# Feature 4: Token - Workflow

**Status: approved for coding on 2026-12-26.**

## Customer flow
```
Customer pays in the Razorpay window
     |
     v
Our server verifies the payment (Feature 3, no change)
     |                              |
 money received              not paid or processing
     |                              |
     v                              v
In one step, the server:       No token. The page shows
 1. saves the payment id       the same messages as now
 2. marks the order "paid"
 3. creates the next token
     |
     v
Order page shows the token in large text
     |
     v
Customer keeps the page open and waits
for the number (Feature 5: kitchen)
```

## Screens
**Order page, paid:** "Paid", "Your token number", the number in large text, and "Please keep this page open. Collect your food at the counter when your number is called." The items and total stay below. This replaces the message that token numbers are not ready yet.

**Order page, unpaid:** no change.

**Menu page:** a "View your last order" link, shown only on a phone that has placed an order. The latest order replaces the older one.

## API flow
No new URL is needed. The `verify` and `check` URLs from Feature 3 create the token when they mark the order paid. Their replies do not change: the phone reloads the order page, and the server puts the token on it.

## Database flow
A new `tokens` table is added. The other tables do not change, so existing data is safe.

**tokens**
| Column | Type | Notes |
|---|---|---|
| id | INTEGER | Primary key |
| order_id | INTEGER | Links to `orders.id`; unique, so one token per order |
| token_date | TEXT | Date in India, such as 2026-12-26 |
| token_number | INTEGER | 1 or more |
| created_at | TEXT | Date and time in UTC |

`token_date` and `token_number` together are unique, so the database itself refuses the same number twice in a day.

## How the server creates a token
This happens inside `mark_as_paid` in `app/routes/payments.py`, the only place that marks an order paid.
1. Save the payment id and the "paid" status. SQLite now makes any other save wait.
2. If the order already has a token, stop. Nothing changes.
3. Find today's highest token number, add 1 and save it. The first token of the day is 1.
4. Finish all the saves together. If any step fails, none of them is kept.

Because other saves wait during step 1, two customers paying together cannot get the same number.

If saving fails, the money is still safe at Razorpay. The customer taps "Check payment" or opens the order page again, and the server repeats these steps.

The new table is created by running `scripts.seed_data` again, as in Feature 3. Your database has no paid orders now, so no old order needs a token.

## Practice payment
`scripts/practice_server.py` starts the same app with a pretend Razorpay and a separate database, `instance/practice.db`.
- It opens only on your own computer (`127.0.0.1`), not on the Wi-Fi.
- It shows a pretend payment window with "Pay" and "Fail" buttons.
- The real app (`run.py`) never uses this file.
