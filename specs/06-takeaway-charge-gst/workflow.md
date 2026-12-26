# Feature 6: Takeaway Charge and GST on the Bill - Workflow

**Status: approved for coding on 2026-12-26. Feature approved by the user on 2026-12-26.**

## Flow
```
Cart page: customer chooses "Eat here" or "Takeaway"
     |
     v
Phone sends item ids, quantities and the choice  (no amounts)
     |
     v
Server: items total + takeaway charge (₹10 × pieces) = total to pay
     |
     v
Cart page shows the new total  -->  customer taps "Confirm order"
     |
     v
Server calculates everything again, and saves the order and its bill together
     |
     v
Order page shows the bill  -->  Pay (Razorpay gets the same total)  -->  token and kitchen, no change
```

## Screens
**Cart page:** the choice moves above the total, so the customer sees the total change.
```
Where will you eat?
( ) Eat here    ( ) Takeaway (+₹10 per piece)

Items total                 ₹190
Takeaway charge (3 × ₹10)    ₹30     <- only for takeaway
Total (includes GST)        ₹220
```
**Order page:** the same bill before and after payment.
```
Items total                 ₹190
Takeaway charge (3 × ₹10)    ₹30     <- only for takeaway
Total (includes GST)        ₹220

GST included in the total
Amount before GST        ₹209.52
CGST 2.5%                  ₹5.24
SGST 2.5%                  ₹5.24
GSTIN                     SAMPLE
Sample GST details. Not a tax invoice.
```

## API flow
No new URLs are needed.

| Method and URL | Change |
|---|---|
| POST `/api/cart` | Also reads `order_type`. Also returns the items total and the takeaway charge |
| POST `/api/orders` | Same request. Saves the charge in the total, and saves the bill |
| GET `/orders/<public_id>` | Also shows the bill |
| Payment, token and kitchen URLs | No change |

If `/api/cart` gets no choice or an unknown choice, it shows the total without a charge. `/api/orders` still refuses it with "Please choose Eat here or Takeaway."

## Calculation
All values are kept together in a new file, `app/bill.py`, with the sample values clearly marked.
The GST rate is stored in hundredths of a percent, so 5% = 500 and no decimals are needed.

```
takeaway charge   = 1000 × pieces                (0 for eat here)
total             = items total + takeaway charge
CGST              = total × 250 / 10500          (rounded to the nearest paisa)
SGST              = same as CGST
amount before GST = total - CGST - SGST
```
We divide by 10500 (105%) because the total already contains the 5% GST.

## Database flow
One new table is added. The other tables do not change, so existing data is safe.

**order_bills**
| Column | Type | Notes |
|---|---|---|
| order_id | INTEGER | Primary key; links to `orders.id`, so one bill per order |
| charge_per_piece_paise | INTEGER | 1000 for takeaway, 0 for eat here |
| takeaway_charge_paise | INTEGER | Charge for all pieces |
| gst_rate | INTEGER | 500 means 5% |
| cgst_paise | INTEGER | |
| sgst_paise | INTEGER | |
| gstin | TEXT | `SAMPLE` for now |

- The order, its items and its bill are saved together, or not at all.
- An order with no row here was made before this feature. Its page looks the same as before.
- The table is created by running `scripts.seed_data` again. **The real app cannot save new orders until this is done.** The practice server does it by itself.
