# Feature 5: Kitchen dashboard - Workflow

**Status: approved for coding on 2026-12-26. Feature approved by the user on 2026-12-26.**

## Flow
```
Customer pays -> order is "paid" and has a token (Feature 4, no change)
     |
     v
Kitchen screen asks the server for orders every 5 seconds
     |
     v
  New  --"Start preparing"-->  Preparing  --"Mark ready"-->  Ready  --"Collected"-->  leaves the list
     |                             |                           |
     +------ the customer's order page shows the same step ----+

"Undo" moves an order back one step.
```

## Screens
**Kitchen login (`/kitchen/login`):** a password box and a "Log in" button. A wrong password shows "Wrong password."

**Kitchen dashboard (`/kitchen`):** three groups: New, Preparing and Ready. They are side by side on a wide screen and one below another on a phone. Each order is a card with:
- the token in large text
- "Eat here" or "Takeaway"
- the time of payment in India time
- each item with its quantity, such as "2 × Masala Dosa"
- one button for the next step, and a small "Undo" button

The top has "Log out". Recently collected orders are in a small list at the bottom, so a wrong "Collected" tap can be undone.

Browsers block sound until someone taps the page, so the top also has a "Turn on sound" button.

**Customer's order page, paid:** one new line under the token: "Order received", "Preparing your food", "Ready. Please collect it at the counter." or "Collected". It checks every 5 seconds and stops after "Collected".

## API flow
| Method and URL | Who | What it does |
|---|---|---|
| GET `/kitchen/login` | Anyone | Shows the login page |
| POST `/kitchen/login` | Anyone | Checks the password and starts a login session |
| POST `/kitchen/logout` | Staff | Ends the session |
| GET `/kitchen` | Staff | Shows the dashboard page |
| GET `/api/kitchen/orders` | Staff | Returns today's paid orders |
| POST `/api/kitchen/orders/<id>/status` | Staff | Moves an order one step |
| GET `/api/orders/<public_id>/status` | Customer with the order link | Returns only the step of that order |

The status request sends the step the screen shows now and the step wanted: `{"from": "new", "to": "preparing"}`. The server saves it only if the order is still at `from`. This makes double taps and two screens safe.

**Replies when something is wrong**
- 400: the data or the step is not valid
- 401: not logged in (a page sends the person to the login page instead)
- 404: no paid order with this id
- 409: another screen already moved this order; the screen loads the list again

## Login
- `.env` gets two new values: `KITCHEN_PASSWORD` and `SECRET_KEY`. Flask uses the secret key to sign the login cookie, so nobody can make a fake one.
- If either value is missing, the login page says the dashboard is not set up. The menu, cart and payment still work.
- The cookie cannot be read by page scripts (`HttpOnly`). `SameSite=Strict` stops other websites from using it.
- The practice server uses its own practice password, so no `.env` change is needed for testing.
- Known limit: wrong password attempts are not counted or blocked, so choose a long password.

## Database flow
One new table is added. The other tables do not change, so existing data is safe.

**kitchen_orders**
| Column | Type | Notes |
|---|---|---|
| order_id | INTEGER | Primary key; links to `orders.id`, so one row per order |
| status | TEXT | `new`, `preparing`, `ready` or `collected` |
| updated_at | TEXT | Date and time in UTC |

- A paid order with no row here is "new". The payment code therefore does not change, and orders already paid also work.
- `orders.status` stays `paid`, because Features 3 and 4 depend on it.
- The list joins `orders`, `tokens` and `order_items`, and takes only `paid` orders with today's `token_date`.
- The table is created by running `scripts.seed_data` again, as in Features 3 and 4.
