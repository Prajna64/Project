# Feature 2: Cart and Order - Workflow

**Status: approved for coding on 2026-12-26.**

## Customer flow
```
Menu page: tap Add, + or -
     |
     v
Cart is saved in the phone's browser
     |
     v
Cart page: the server checks the items and calculates the total
     |
     v
Choose "Eat here" or "Takeaway", then tap "Confirm order"
     |
     v
Server checks everything again
     |                      |
   valid                 problem
     |                      |
     v                      v
Order saved as        Clear message, nothing saved,
"pending payment"     cart is kept
     |
     v
Order page (Feature 3 will add payment here)
```

## Screens
**1. Menu page (changed):** an Add button on each available item. After tapping, it becomes `- 1 +`. A bar at the bottom shows the item count and a "View cart" link.

**2. Cart page (new):** items, quantities, line totals, order total, a choice of "Eat here" or "Takeaway", and "Confirm order". An empty cart shows a link back to the menu.

**3. Order page (new):** the saved items, the total and "Pending payment". It clearly says that the order is not paid and that no token has been given yet.

## API flow
| Method | URL | Phone sends | Result |
|---|---|---|---|
| GET | `/cart` | Nothing | 200 with the cart page |
| POST | `/api/cart` | Item ids and quantities | 200 with names, prices, totals and any problem items; saves nothing |
| POST | `/api/orders` | Item ids, quantities, order type and checkout key | 201 with the order page link |
| GET | `/orders/<public_id>` | Nothing | 200 with the order page, or 404 |

For `POST /api/orders`:
- Repeating the same checkout key returns the first order with 200.
- Bad data returns 400 with a message.
- An unavailable item returns 409 with a message.

## Where the cart is kept
The cart stays in the browser's `localStorage`, as item ids, quantities, the order type and the checkout key. It never holds prices. It survives a refresh and needs no login. The database stores only confirmed orders.

The phone creates a random checkout key for the cart and makes a new one whenever the cart changes. This lets the server recognise a double tap or a retry.

## Database flow
The order and its items are saved in one transaction: either everything is saved or nothing is.

**orders**
| Column | Type | Notes |
|---|---|---|
| id | INTEGER | Primary key, used only inside the system |
| public_id | TEXT | Unique random code for the order page link |
| checkout_key | TEXT | Unique; stops duplicate orders |
| order_type | TEXT | `eat_here` or `takeaway` |
| status | TEXT | `pending_payment` |
| total_paise | INTEGER | Calculated by the server |
| created_at | TEXT | Date and time in UTC |

**order_items**
| Column | Type | Notes |
|---|---|---|
| id | INTEGER | Primary key |
| order_id | INTEGER | Links to `orders.id` |
| menu_item_id | INTEGER | Links to `menu_items.id` |
| item_name | TEXT | Copy of the name when ordered |
| unit_price_paise | INTEGER | Copy of the price when ordered |
| quantity | INTEGER | 1 to 10 |

Line total = `unit_price_paise` x `quantity`.
