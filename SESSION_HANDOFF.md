# Session Handoff

Read this file and `CLAUDE.md` (project rules) before doing anything.

## 1. Latest change: the project runs on a Mac
**Status: approved by the user on 2026-12-27.** It is on the branch `feature/mac-support`. All 330 automated tests pass on a Mac with Chrome.
This is a setup fix, not a new feature, so it has no `specs/` folder.
- `run.py` reads `PORT` from `.env`. Without it, the app uses 5000 as before. On a Mac, AirPlay often uses 5000, so use 5050.
- `tests/conftest.py` uses Google Chrome for the page tests if Microsoft Edge is not installed.
- `README.md` has Mac steps, and `.env.example` explains `PORT`.

**Not tested yet:** scanning the QR code with a phone, and the new code on Windows.

### Last feature
**Feature 6: Takeaway charge and GST on the bill.** All 330 automated tests pass.
**Status: approved by the user on 2026-12-26.** Merged into `main` (pull request #6).

Takeaway orders pay ₹10 for every piece. The order page shows a bill with the items total, takeaway charge, total,
amount before GST, CGST, SGST and GSTIN. GST is already inside the total and is never added.

**The GST values are samples, not confirmed by the owner:** 5% (CGST 2.5% + SGST 2.5%), included in menu prices and in the takeaway charge, GSTIN "SAMPLE".
**Not tested yet: a payment with real Razorpay test keys.** The tests and the practice server use a pretend Razorpay.

Features 1 to 5 are approved and merged into `main` (pull requests #1 to #5).

**User's decisions for Feature 6:** the ₹10 charge counts every piece, sample GST values until the owner confirms,
GST details only on the order page, and no bill number, date, print or PDF for now.

## 2. Files changed
| Files | Purpose |
|---|---|
| `specs/06-takeaway-charge-gst/` | Requirements, workflow and tasks |
| `app/bill.py` | The charge, the sample GST values and the calculation |
| `app/schema.sql` | New table `order_bills` |
| `app/routes/orders.py` | Adds the charge to the total, saves the bill and shows it |
| `cart.html`, `cart_page.js`, `order.html`, `style.css` | Charge on the cart page, bill on the order page |
| `tests/test_bill.py`, `test_browser_bill.py` | New tests |
| `tests/test_orders.py`, `test_db.py`, `test_browser.py`, `test_browser_token.py` | Old tests updated for the charge and the new table |
| `README.md` | Where to change the charge and GST values |

## 3. How to run and test
On a Mac, follow "Run the project (Mac)" in `README.md`.
On Windows, run these in PowerShell inside the project folder. First-time setup is in `README.md`.
```
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m scripts.seed_data
.venv\Scripts\python -m pytest
.venv\Scripts\python run.py
```
Then open http://localhost:5000/ or scan `qr_codes\counter_qr.png` with a phone on the same Wi-Fi.

To test everything without Razorpay keys or `.env` changes, run the practice server on the computer:
```
.venv\Scripts\python -m scripts.practice_server
```
Customer: http://127.0.0.1:5001/ - Kitchen: http://127.0.0.1:5001/kitchen (password `practice-kitchen`)

## 4. Pending
- [x] User approves Feature 6
- [x] Pull request for Feature 6 is merged
- [ ] Push `feature/mac-support`, then create and merge its pull request
- [ ] Before using the real app: stop the old server on port 5000, run `scripts.seed_data` (without the new table,
      order pages do not open and new orders cannot be saved), and add `KITCHEN_PASSWORD` and `SECRET_KEY` to `.env`
- [ ] **After the whole project is complete:** the user adds the Razorpay test keys to `.env`. Then create one
      real test order, and test success, failure, a closed window and a refresh (tasks 3 and 19 in `specs/03-payment/tasks.md`)
- [ ] **Before real customers use it:** the owner or accountant confirms the GST rate, whether menu prices and the takeaway
      charge include GST, the GSTIN, and what a legal GST bill must contain. Then change the values in `app/bill.py`

Good to know:
- Repository: https://github.com/Prajna64/Project. `gh` is not installed, so the user creates and merges pull requests in the browser.
- The QR code contains the computer's Wi-Fi address. If it changes, update `BASE_URL` in `.env` and run `generate_qr` again. Do not print it until there is a permanent web address.
- The restaurant name and menu are sample data.
- An order is paid when `orders.status` is `paid`. Only `mark_as_paid` in `app/routes/payments.py` sets it, and only it creates tokens. Kitchen progress is separate, in `kitchen_orders`; a paid order with no row there is "new".
- Token numbers repeat every day. To find one order, use `token_date` (date in India) together with `token_number`.
- Wrong kitchen password attempts are not counted or blocked, so the password must be long.
- Restart a running server after changing Python code. Two copies can run on port 5000 at once on Windows, so stop the old one first.
- The charge and GST values are at the top of `app/bill.py`. They are copied to `order_bills` for each order, so changes do not affect old bills.
- `orders.total_paise` includes the takeaway charge. An order with no row in `order_bills` was made before Feature 6.

## 5. Next feature
All six features are built. No Feature 7 has been decided. The user chooses between a new feature and setting up the real app
(the kitchen password, the Razorpay test keys and one real test payment).

## 6. Prompt for the next session
Use this after the pull request is merged:
```
Read CLAUDE.md and SESSION_HANDOFF.md completely. Check that the Mac support branch (feature/mac-support) is merged into main, and that all tests pass. The GST details are waiting for the owner, so do not stop for them. If anything else unexpected is pending, tell me and stop.
In this session, do not build a new feature. Help me set up the real app step by step: stop the old server, run scripts.seed_data, add KITCHEN_PASSWORD, SECRET_KEY and the Razorpay test keys to .env, and test one real Razorpay test payment. Never ask me to paste the keys in the chat.
```
