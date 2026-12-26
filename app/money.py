"""Shows money as text. Everywhere else, money is a whole number of paise."""


def format_rupees(paise):
    """Change paise to rupee text: 12000 -> ₹120, 12050 -> ₹120.50"""
    if paise < 0:
        raise ValueError("Price cannot be negative")
    rupees, remaining_paise = divmod(paise, 100)
    if remaining_paise:
        return f"₹{rupees}.{remaining_paise:02d}"
    return f"₹{rupees}"
