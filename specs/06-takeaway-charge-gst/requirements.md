# Feature 6: Takeaway Charge and GST on the Bill - Requirements

**Status: approved for coding on 2026-12-26. Feature approved by the user on 2026-12-26.**

## Goal
Takeaway orders pay ₹10 extra for every piece, and the customer's bill shows how much GST is inside the total.

## User stories
- **US1:** As a customer, I see the takeaway charge before I confirm, so that the total does not surprise me.
- **US2:** As a customer, I see the GST on my bill, so that I know what I paid for.
- **US3:** As the restaurant, we collect the takeaway charge with the payment, so that packing costs are covered.
- **US4:** As the restaurant, old bills stay the same when we change the charge or the GST rate later.

## Inputs
| Input | Where it comes from |
|---|---|
| Item ids, quantities, eat here or takeaway | The customer's phone |
| Item prices | Our database |
| Takeaway charge, GST rate and GSTIN | One file on the server, `app/bill.py` |

## Outputs
- The cart page shows the items total, the takeaway charge and the total to pay
- The order page shows the full bill with CGST, SGST and GSTIN
- The charge and GST details are saved with each order

## Values
| Value | Used now | Confirmed? |
|---|---|---|
| Takeaway charge | ₹10 (1000 paise) for each piece | Yes, by the user on 2026-12-26 |
| GST rate | 5%, shown as CGST 2.5% and SGST 2.5% | **Sample** |
| Menu prices | Already include GST | **Sample for the bill** (decided in Feature 2, owner to confirm) |
| Takeaway charge | Already includes GST | **Sample** |
| GSTIN | The word `SAMPLE` | **Sample** |

The owner or accountant must confirm the sample values before real customers use the app.

## Rules
- Every piece counts, including drinks: 2 Masala Dosa + 1 Filter Coffee = 3 pieces = ₹30.
- "Eat here" orders have no takeaway charge.
- The server calculates the charge, the GST and the total. Amounts sent by the phone are ignored.
- The takeaway charge is part of `orders.total_paise`, so Razorpay collects it.
- GST is already inside the total. It is shown, but never added on top.
- All money is stored in paise as whole numbers.
- CGST and SGST are each rounded to the nearest paisa. "Amount before GST" is the rest, so the three always add up exactly to the total.
- While the GSTIN is `SAMPLE`, the bill clearly says that the GST details are samples.

## Examples
| 2 Masala Dosa + 1 Filter Coffee | Eat here | Takeaway |
|---|---|---|
| Items total | ₹190 | ₹190 |
| Takeaway charge | not shown | ₹30 |
| **Total to pay** | **₹190** | **₹220** |
| Amount before GST | ₹180.96 | ₹209.52 |
| CGST 2.5% | ₹4.52 | ₹5.24 |
| SGST 2.5% | ₹4.52 | ₹5.24 |

## Acceptance criteria
- [x] **AC1:** A takeaway order pays ₹10 for every piece, counting quantities.
- [x] **AC2:** An "Eat here" order pays no charge, and no charge line is shown.
- [x] **AC3:** Changing between "Eat here" and "Takeaway" on the cart page updates the charge and the total.
- [x] **AC4:** Before choosing, the customer can see that takeaway costs ₹10 extra per piece.
- [x] **AC5:** The saved total, the total on the Pay button and the amount sent to Razorpay are the same.
- [x] **AC6:** A charge, GST or total sent by the phone is ignored.
- [x] **AC7:** The order page shows the items total, takeaway charge, total, amount before GST, CGST, SGST and GSTIN, before and after payment.
- [x] **AC8:** Amount before GST + CGST + SGST always equals the total exactly.
- [x] **AC9:** The bill says that the GST details are samples.
- [x] **AC10:** Changing the charge, GST rate or GSTIN later does not change a saved bill.
- [x] **AC11:** Orders saved before this feature still open with their old total, and show no takeaway charge or GST details.
- [x] **AC12:** Unavailable items on the cart page do not add to the takeaway charge.
- [x] **AC13:** Tapping "Confirm order" twice still creates one order with one charge.
- [x] **AC14:** The pages work on a 360 px wide phone with no sideways scrolling.

## Not in this feature
Different charges or GST rates for different items, a screen to change these values, discounts, refunds, GST reports, and changes to the kitchen dashboard.

## Decisions
Answered by the user on 2026-12-26:
1. **Sample values:** used until the owner confirms them.
2. **Where to show GST:** only on the order page. The cart keeps "Total (includes GST)".
3. **Kind of bill:** the order page is enough. No bill number, date, print or PDF. The accountant must say what a legal GST bill needs.
