# Feature 4: Token - Requirements

**Status: approved for coding on 2026-12-26. Feature approved by the user on 2026-12-26.**

## Goal
When the server has verified a payment, the order gets one token number. The customer sees it on their phone and uses it to collect the food.

## User stories
- **US1:** As a customer, I see my token right after paying so that I know which number to listen for.
- **US2:** As a customer, I see the same token if I refresh or open the page again.
- **US3:** As the restaurant, only paid orders have a token, so that we never cook an unpaid order.
- **US4:** As the restaurant, two orders never share a token on the same day, so that food goes to the right person.

## Inputs
| Input | Where it comes from |
|---|---|
| Verified payment | Our server, using the checks from Feature 3 |
| Last token number used | Our database |
| Today's date in India | The server's clock, never the phone |

## Outputs
- One token saved for the order
- The token shown in large text on the order page

## Rules
- Only the server creates a token. A token number sent by the phone is ignored.
- The token is created in the same step that marks the order "paid". Both are saved, or neither is.
- One order has only one token, and it never changes.
- An unpaid or "processing" order has no token.
- The token follows the order of payment, not the order of confirming the cart.
- The token is only a number to call out. It is not a password, and it cannot open an order page.
- Numbers start again at 1 each day, at midnight India time.
- The token is shown as a plain number, such as 7.
- The menu page has a link back to the latest order from that phone.

## Acceptance criteria
- [x] **AC1:** After a verified payment, the order has one token and the order page shows it in large text.
- [x] **AC2:** An unpaid, failed or processing order has no token, and its page shows none.
- [x] **AC3:** A wrong signature, a wrong amount or a payment for another order creates no token.
- [x] **AC4:** Refreshing, or repeating "verify" or "check", keeps the same token and creates no new one.
- [x] **AC5:** Two confirmations of one order at the same moment create one token.
- [x] **AC6:** Two orders paid at the same moment get different tokens.
- [x] **AC7:** Tokens go up by one in the order of payment, and unpaid orders use no numbers.
- [x] **AC8:** If saving the token fails, the order is not marked paid. "Check payment" can then finish both.
- [x] **AC9:** The first token of a new day in India is 1, and yesterday's tokens do not change.
- [x] **AC10:** A payment found later by "Check payment" also gets a token.
- [x] **AC11:** A token number sent by the phone is ignored.
- [x] **AC12:** The order page works on a 360 px wide phone with no sideways scrolling, even with a 4-digit token.
- [x] **AC13:** After closing the order page, the customer can open it again from the menu page on the same phone.

## Not in this feature
Kitchen dashboard, "preparing" and "ready" status, calling or announcing tokens, SMS, printing, and cancelling or refunding orders.

## Decisions
1. **Numbering:** tokens start again at 1 each day, at midnight India time. The restaurant is not open past midnight.
2. **Look:** a plain number, such as 7.
3. **Finding the token again:** the menu page shows a "View your last order" link. Only the order link is saved on that phone.
4. **Testing without Razorpay keys:** a separate practice server with a pretend payment and its own database. It works only on the user's computer, and the real app has no way to skip payment.
