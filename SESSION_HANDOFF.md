# Session Handoff

Read this file and `CLAUDE.md` (project rules) before doing anything.

## 1. Feature in this session
**Feature 2: Cart and Order.** Built on the branch `feature/cart-order`, and all 113 automated tests pass.
**Status: approved by the user on 2026-12-26.** Committed and pushed; see "Pending" for the pull request.

A customer adds items, changes quantities, chooses "Eat here" or "Takeaway", and confirms.
The order is saved as "pending payment". There is no payment or token yet.

Feature 1 (Counter QR and Menu) is approved and merged into `main` (pull request #1).

**User's decisions:** prices include GST, no name or phone number, at most 10 of each item, no cooking
notes, and no changes after confirming (the customer starts a new order).

## 2. Files changed
| Files | Purpose |
|---|---|
| `specs/02-cart-order/` | Requirements, workflow and tasks |
| `app/schema.sql` | New tables `orders` and `order_items` |
| `app/routes/orders.py` | Cart page, price check, saving an order, order page |
| `app/money.py` | `format_rupees`, moved here from `app/__init__.py` |
| `app/static/cart.js`, `menu.js`, `cart_page.js` | Cart in the browser, menu buttons, cart page |
| `app/templates/cart.html`, `order.html` | New pages |
| `app/__init__.py`, `base.html`, `menu.html`, `style.css` | Changed for the cart |
| `tests/test_orders.py`, `tests/test_browser.py` | Server tests, and cart tests in a real browser |
| `tests/test_db.py`, `requirements.txt`, `README.md` | Updated; Playwright added for the browser tests |

## 3. How to run and test
Run these in PowerShell inside the project folder. First-time setup is in `README.md`.
```
.venv\Scripts\python -m scripts.seed_data
.venv\Scripts\python -m pytest
.venv\Scripts\python run.py
```
Then open http://localhost:5000/ or scan `qr_codes\counter_qr.png` with a phone on the same Wi-Fi.

## 4. Pending
- [ ] User creates and merges the pull request for `feature/cart-order` on GitHub
- [ ] Update `main` on the computer and delete the merged branches

Good to know:
- Repository: https://github.com/Prajna64/Project. `gh` is not installed, so the user creates and merges pull requests in the browser.
- The QR code contains the computer's Wi-Fi address. If it changes, update `BASE_URL` in `.env` and run `generate_qr` again. Do not print it until there is a permanent web address.
- The restaurant name and menu are sample data.
- `orders.public_id` is only for the order page link. It is not the token.

## 5. Next feature
**Feature 3: Payment.** Razorpay test mode, verified on the server. No token yet.

## 6. Prompt for the next session
Use this only after Feature 2 is approved and merged:
```
Read CLAUDE.md and SESSION_HANDOFF.md completely. Check that Feature 2 is approved and merged into main, and that all tests pass. If not, tell me what is pending and stop.
In this session, work on ONLY Feature 3: Payment. Create requirements.md, workflow.md and tasks.md in specs/03-payment/, show me a short summary, ask me anything that is unclear, and stop. Do not write code until I say "approved, start coding".
```
