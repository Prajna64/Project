"""Feature 6: the takeaway charge and the GST shown on the bill.

GST is already inside the total. We only show how much of the total is GST, and never add it.
"""

from app.db import get_db

TAKEAWAY_CHARGE_PAISE = 1000  # ₹10 for every piece

# SAMPLE VALUES. The owner or accountant must confirm these before real customers use the app.
# They must also confirm that menu prices and the takeaway charge already include GST.
SAMPLE_GSTIN = "SAMPLE"
GST_RATE = 500  # in hundredths of a percent, so 500 = 5% (half is CGST and half is SGST)
GSTIN = SAMPLE_GSTIN  # the bill shows a "sample" note until this is changed


def charge_per_piece(order_type):
    """Return the extra charge for one piece in paise. Only takeaway has a charge."""
    return TAKEAWAY_CHARGE_PAISE if order_type == "takeaway" else 0


def half_of_gst(total_paise, gst_rate):
    """Return the CGST inside a total, rounded to the nearest paisa. SGST is the same amount."""
    # The total is 100% + GST. Example for 5%: total x 2.5 / 105, written in whole numbers.
    divisor = 2 * (10000 + gst_rate)
    return (total_paise * gst_rate + divisor // 2) // divisor


def save_bill(order_id, order_type, takeaway_charge_paise, total_paise):
    """Copy the charge and GST details, so later changes do not change old bills.

    save_order calls this while saving the order, so both are saved or neither is.
    """
    gst_paise = half_of_gst(total_paise, GST_RATE)
    get_db().execute(
        """
        INSERT INTO order_bills
            (order_id, charge_per_piece_paise, takeaway_charge_paise,
             gst_rate, cgst_paise, sgst_paise, gstin)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (order_id, charge_per_piece(order_type), takeaway_charge_paise,
         GST_RATE, gst_paise, gst_paise, GSTIN),
    )


def get_bill(order):
    """Return the saved bill for the order page, or None for an order made before Feature 6."""
    row = get_db().execute(
        "SELECT * FROM order_bills WHERE order_id = ?", (order["id"],)
    ).fetchone()
    if row is None:
        return None
    return {
        **dict(row),
        "items_total_paise": order["total_paise"] - row["takeaway_charge_paise"],
        "before_gst_paise": order["total_paise"] - row["cgst_paise"] - row["sgst_paise"],
        "half_rate": f"{row['gst_rate'] / 200:g}%",  # 500 -> 2.5%
        "is_sample": row["gstin"] == SAMPLE_GSTIN,
    }
