# Feature 5: Kitchen dashboard - Requirements

**Status: approved for coding on 2026-12-26. Feature approved by the user on 2026-12-26.**

## Goal
The kitchen sees every paid order with its token and items, and marks its progress until the customer collects the food.

## User stories
- **US1:** As kitchen staff, I see new paid orders without refreshing the page, so that I can start cooking.
- **US2:** As kitchen staff, I see the token, the items, the quantities and "Eat here" or "Takeaway", so that I prepare and pack the right food.
- **US3:** As kitchen staff, I mark an order's progress, so that everyone knows what is left to do.
- **US4:** As the restaurant, only staff can open the dashboard, so that customers cannot see or change orders.
- **US5:** As a customer, I see on my order page when my food is ready.

## Inputs
| Input | Where it comes from |
|---|---|
| Paid orders, items and tokens | Our database (Features 2 to 4) |
| Button taps | Kitchen screen |
| Kitchen password | Typed by staff, and checked with the value in `.env` |

## Outputs
- A list of today's paid orders, oldest first
- The saved progress of each order
- The progress on the customer's order page

## Rules
- Only paid orders appear. Unpaid, failed and "processing" orders never appear.
- The server decides what is shown and which changes are allowed. The screen is never trusted.
- The steps are New -> Preparing -> Ready -> Collected. An order moves one step at a time.
- "Undo" moves an order back one step, even after "Collected".
- Kitchen progress is saved separately. It never changes the payment, the token or the items.
- Prices and payment details are not shown to the kitchen.
- If the internet or server stops, the screen shows a clear warning, because an old list could hide new orders.
- If no kitchen password is set in `.env`, the dashboard stays closed.

## Acceptance criteria
- [x] **AC1:** A paid order appears with its token, items, quantities, order type and time of payment.
- [x] **AC2:** Unpaid, failed and processing orders do not appear.
- [x] **AC3:** Orders are shown in token order, oldest first.
- [x] **AC4:** A new paid order appears within about 5 seconds, without refreshing the page.
- [x] **AC5:** Tapping a button moves the order to the next step, and a refresh keeps it there.
- [x] **AC6:** Skipped steps, unknown steps, unknown orders and unpaid orders are refused, and nothing changes.
- [x] **AC7:** A double tap, or two screens tapping the same order, moves it only one step.
- [x] **AC8:** A collected order leaves the list.
- [x] **AC9:** "Undo" moves an order back one step. A collected order returns to Ready.
- [x] **AC10:** Without logging in, nobody can see or change kitchen orders, even by calling the API directly.
- [x] **AC11:** A wrong or empty password is refused. If no password is set in `.env`, nobody can log in.
- [x] **AC12:** The customer's order page shows the current step without a refresh.
- [x] **AC13:** If the connection is lost, the screen shows a warning. The warning goes away when it works again.
- [x] **AC14:** With no orders, the screen says so clearly.
- [x] **AC15:** At midnight India time, unfinished orders from the earlier day leave the dashboard. They stay saved in the database.
- [x] **AC16:** The screen works on a tablet and a computer, and on a 360 px wide phone with no sideways scrolling.
- [x] **AC17:** After staff turn on sound, a short sound plays for a new order. It does not play again for orders already on the screen.

## Not in this feature
Changing the menu or marking items sold out, cancelling or refunding orders, separate staff accounts, sales reports, printing, SMS, and a big public screen of ready tokens.

## Decisions
1. **Steps:** New -> Preparing -> Ready -> Collected.
2. **Protection:** one shared kitchen password, saved in `.env`.
3. **Customer's page:** it changes by itself to show the current step.
4. **New order alert:** the kitchen screen plays a short sound.
5. **Wrong tap:** an "Undo" button moves an order back one step, including a collected order.
6. **Next day:** unfinished orders leave the dashboard at midnight India time, but stay saved in the database.
