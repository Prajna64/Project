# Session Handoff

Read this file and `CLAUDE.md` (project rules) before doing anything.

## 1. Feature in this session
**Feature 5: Kitchen dashboard.** Built on the branch `feature/kitchen-dashboard`, and all 281 automated tests pass.
**Status: approved by the user on 2026-12-26.** Committed and pushed; see "Pending" for the pull request.

Staff log in at `/kitchen`, see today's paid orders by token, and move them: New -> Preparing -> Ready -> Collected.
The customer's order page shows the same step by itself.

**Not tested yet: a payment with real Razorpay test keys.** The tests and the practice server use a pretend Razorpay.

Features 1 to 4 are approved and merged into `main` (pull requests #1 to #4).

**User's decisions for Feature 5:** four steps, one shared kitchen password in `.env`, live progress for the customer,
a sound for new orders, Undo goes back one step (also from Collected), and unfinished orders leave the screen at midnight India time.
Earlier: keys are added after the whole project is complete, and online payment only.

## 2. Files changed
| Files | Purpose |
|---|---|
| `specs/05-kitchen-dashboard/` | Requirements, workflow and tasks |
| `app/kitchen.py` | Reads and changes the kitchen progress |
| `app/routes/kitchen.py` | Login, dashboard page and kitchen API |
| `app/schema.sql` | New table `kitchen_orders` |
| `app/__init__.py`, `.env.example` | `KITCHEN_PASSWORD` and `SECRET_KEY` settings |
| `app/routes/orders.py`, `order.html`, `order_status.js` | Kitchen progress on the customer's order page |
| `kitchen.html`, `kitchen_login.html`, `base.html`, `kitchen.js`, `api.js`, `style.css` | Kitchen screens |
| `scripts/practice_server.py` | Practice kitchen password |
| `tests/test_kitchen.py`, `test_browser_kitchen.py`, `test_practice_server.py`, `test_db.py`, `conftest.py` | New and changed tests |
| `README.md` | How to set up and open the kitchen dashboard |

## 3. How to run and test
Run these in PowerShell inside the project folder. First-time setup is in `README.md`.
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
- [x] User approves Feature 5
- [ ] User creates and merges the pull request for `feature/kitchen-dashboard` on GitHub
- [ ] Update `main` on the computer and delete the local branch `feature/kitchen-dashboard`
- [ ] Before using the kitchen in the real app: stop the old server on port 5000, run `scripts.seed_data`, and add
      `KITCHEN_PASSWORD` and `SECRET_KEY` to `.env`
- [ ] **After the whole project is complete:** the user adds the Razorpay test keys to `.env`. Then create one
      real test order, and test success, failure, a closed window and a refresh (tasks 3 and 19 in `specs/03-payment/tasks.md`)

Good to know:
- Repository: https://github.com/Prajna64/Project. `gh` is not installed, so the user creates and merges pull requests in the browser.
- The QR code contains the computer's Wi-Fi address. If it changes, update `BASE_URL` in `.env` and run `generate_qr` again. Do not print it until there is a permanent web address.
- The restaurant name and menu are sample data.
- An order is paid when `orders.status` is `paid`. Only `mark_as_paid` in `app/routes/payments.py` sets it, and only it creates tokens. Kitchen progress is separate, in `kitchen_orders`; a paid order with no row there is "new".
- Token numbers repeat every day. To find one order, use `token_date` (date in India) together with `token_number`.
- Wrong kitchen password attempts are not counted or blocked, so the password must be long.
- Restart a running server after changing Python code. Two copies can run on port 5000 at once on Windows, so stop the old one first.

## 5. Next feature
**Feature 6: Takeaway charge and GST on the bill.** Requested by the user on 2026-12-26:
- Takeaway (parcel) orders pay an extra charge. "Eat here" orders do not.
- The customer's bill shows the GST.

Not decided yet. Ask the user, and do not assume:
1. How much is the takeaway charge, and is it for each order or for each item?
2. Which GST rate applies?
3. Do menu prices already include GST (the bill only shows the part that is GST), or is GST added on top?
   In Feature 2 the user decided that menu prices include GST, and the pages say "Total (includes GST)".
4. Does GST also apply to the takeaway charge?
5. Should the bill show CGST and SGST separately, and a GSTIN?

Good to know for this feature:
- The total is calculated in `price_cart` and `save_order` in `app/routes/orders.py`. Razorpay is asked for `orders.total_paise`, so the charge must be part of that total.
- `CREATE TABLE IF NOT EXISTS` does not add columns to the existing `orders` table, so existing databases need a safe way to get new columns or a new table.
- Save the charge and GST with each order, so later changes do not change old bills.

## 6. Prompt for the next session
Use this only after the Feature 5 pull request is merged:
```
Read CLAUDE.md and SESSION_HANDOFF.md completely. Check that Feature 5 is approved and merged into main, and that all tests pass. The Razorpay keys are postponed until the project is complete, so do not stop for them. If anything else is pending, tell me and stop.
In this session, work on ONLY Feature 6: Takeaway charge and GST on the bill. Create requirements.md, workflow.md and tasks.md in specs/06-takeaway-charge-gst/, show me a short summary, ask me anything that is unclear, and stop. Do not write code until I say "approved, start coding".
```
