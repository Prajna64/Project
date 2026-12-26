# Feature 1: Counter QR and Menu - Requirements

## Goal
The restaurant is self service. A customer scans the one QR code near the billing counter and sees the menu on their phone. No app install, no login and no table number.

## User stories
- **US1:** As a customer, I scan the QR code near the counter so that I can see the menu without waiting in the queue.
- **US2:** As a customer, I see items grouped by category with prices so that I can choose easily.
- **US3:** As restaurant staff, I get one printable QR image so that I can place it near the counter.

## Inputs
| Input | Where it comes from |
|---|---|
| Menu items | Sample data loaded by a script |
| `BASE_URL` | `.env` file; the web address put inside the QR code |
| `RESTAURANT_NAME` | `.env` file |

## Outputs
- A mobile menu page showing the restaurant name, categories and items
- One PNG QR image with "Scan to order" printed below it
- A friendly page when a link is wrong

## Rules
- Everyone uses the same QR code. Later, the token number alone identifies each order.
- Prices are stored in **paise** as whole numbers (Rs 120.00 = 12000). This avoids decimal rounding mistakes, and Razorpay also uses paise.
- Unavailable items are shown as "Not available", not hidden.

## Acceptance criteria
- [x] **AC1:** The script creates one QR image that contains the menu link.
- [x] **AC2:** The link opens the menu directly, without a table number or login.
- [x] **AC3:** Items are grouped by category and show name, description, price in rupees, and a veg/non-veg mark.
- [x] **AC4:** Unavailable items are clearly marked "Not available".
- [x] **AC5:** A wrong link shows a friendly "Page not found" page with status 404.
- [x] **AC6:** The page is easy to read on a 360 px wide phone, with no sideways scrolling.
- [x] **AC7:** Loading the sample data twice does not create duplicates.

## Not in this feature
Cart, Add button, orders, payment, token, kitchen screen, and an admin page to edit the menu.

## Decisions
- Restaurant name: "My Restaurant" as a placeholder
- One QR code at the counter, no tables (changed after the first test)
- Text only, no photos

### Sample menu
| Category | Items (price in rupees) |
|---|---|
| Starters | Veg Manchurian 140, Paneer Tikka 180, Chicken 65 190 |
| Main Course | Veg Biryani 170, Chicken Biryani 220, Paneer Butter Masala 200 |
| South Indian | Masala Dosa 80, Idli Vada 60, Set Dosa 70 |
| Drinks | Filter Coffee 30, Fresh Lime Soda 50, Mango Lassi 80 (marked not available, to test AC4) |
