# Feature 1: Counter QR and Menu - Workflow

## Setup flow (staff or developer, one time)
1. Set `BASE_URL` in the `.env` file.
2. Run the sample data script. It creates the menu in the database.
3. Run the QR script. It saves `qr_codes/counter_qr.png`.
4. Print the image and place it near the billing counter.

## Customer flow
```
Scan the QR code near the billing counter
     |
     v
Phone opens BASE_URL/
     |
     v
Menu page (categories, items, prices)
     |
     v
Later features: cart -> payment -> token -> collect at the counter
```

## Screens
**1. Menu page:** restaurant name and "Self Service" at the top, then category links, then the items under each category.

**2. Page not found:** a short, friendly message for wrong links.

## API flow
| Method | URL | Result |
|---|---|---|
| GET | `/` | 200 with the menu page |
| GET | any wrong link | 404 with the friendly page |

Flask reads the categories and items, then creates the full HTML page on the server, so no separate JSON API is needed here.

## Database flow
This feature only reads from the database when a customer opens the page. Only the sample data script writes to it.

**categories**
| Column | Type | Notes |
|---|---|---|
| id | INTEGER | Primary key |
| name | TEXT | Unique |
| sort_order | INTEGER | Order on the page |

**menu_items**
| Column | Type | Notes |
|---|---|---|
| id | INTEGER | Primary key |
| category_id | INTEGER | Links to `categories.id` |
| name | TEXT | Unique within its category |
| description | TEXT | Short text |
| price_paise | INTEGER | Rs 120.00 = 12000 |
| is_veg | INTEGER | 1 = veg, 0 = non-veg |
| is_available | INTEGER | 1 = available, 0 = not available |

## Testing on a phone
`localhost` on a phone means the phone itself, so it will not reach the computer. For testing:
1. Connect the phone and computer to the same Wi-Fi.
2. Set `BASE_URL` to the computer's Wi-Fi address, for example `http://192.168.1.10:5000`.
3. Generate the QR code again if this address changes.

Windows Firewall may ask for permission the first time. Real restaurant use will need a permanent web address before the QR code is printed.
