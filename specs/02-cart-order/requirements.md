# Feature 2: Cart and Order - Requirements

**Status: approved for coding on 2026-12-26.**

## Goal
A customer adds menu items to a cart, changes quantities, and confirms. The server saves the order as "pending payment".

## User stories
- **US1:** As a customer, I add items from the menu so that I can order without waiting in the queue.
- **US2:** As a customer, I change quantities or remove items so that I can correct mistakes.
- **US3:** As a customer, I see the total before I confirm so that I know what I will pay.
- **US4:** As the restaurant, we save each confirmed order so that the payment feature can use it next.

## Inputs
| Input | Where it comes from |
|---|---|
| Item ids and quantities | The customer's phone |
| Eat here or takeaway | The customer's choice on the cart page |
| Checkout key (a random code for this cart) | The customer's phone; stops duplicate orders |
| Item names, prices and availability | The database, never the phone |

## Outputs
- Add, + and - buttons on the menu, and a bar showing the number of items in the cart
- A cart page with quantities, line totals and the order total
- A saved order with the status "pending payment", and a page showing it

## Rules
- The phone sends only item ids, quantities, eat here or takeaway, and the checkout key. The server calculates every price and total.
- All money is stored in paise as whole numbers.
- Each order keeps its own copy of the item names and prices, so later menu changes do not change old orders.
- The server refuses the whole order if any item is unavailable or does not exist, and tells the customer which item to remove.
- Quantities must be whole numbers, from 1 to 10.
- Tapping "Confirm order" twice creates only one order.
- The order page link uses a long random code, so customers cannot guess each other's orders.
- That code is not the token. The token is created in Feature 4, only after verified payment.

## Acceptance criteria
- [x] **AC1:** Available items have an Add button. Unavailable items do not.
- [x] **AC2:** The customer can increase, decrease and remove items.
- [x] **AC3:** The cart is still there after the page is refreshed.
- [x] **AC4:** The cart page shows each line total and the order total, calculated by the server.
- [x] **AC5:** Confirming saves the order and its items as "pending payment".
- [x] **AC6:** Prices or totals sent by the phone are ignored.
- [x] **AC7:** An empty cart, a wrong quantity, or an unknown or unavailable item gives a clear message, and nothing is saved.
- [x] **AC8:** Sending the same confirmation twice creates only one order.
- [x] **AC9:** Changing a menu price later does not change a saved order.
- [x] **AC10:** A wrong order link shows the friendly "Page not found" page.
- [x] **AC11:** The pages work on a 360 px wide phone with no sideways scrolling.
- [x] **AC12:** If the network fails, the customer sees a message and the cart is not lost.
- [x] **AC13:** The customer must choose "Eat here" or "Takeaway", and the choice is saved with the order.

## Not in this feature
Payment, token, kitchen dashboard, login, discounts and order cancellation.

## Decisions
1. **Tax:** menu prices already include GST. Nothing is added to the total.
2. **Customer details:** we do not ask for a name or phone number. The token identifies the order.
3. **Eat here or takeaway:** the customer must choose one.
4. **Quantity limit:** 10 of each item.
5. **Cooking notes:** not in this version.
6. **Changes after confirming:** not possible. The customer starts a new order. An unpaid order is never sent to the kitchen.
