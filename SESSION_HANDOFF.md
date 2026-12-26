# Session Handoff

Read this file and `CLAUDE.md` (project rules) before doing anything.

## 1. Feature in this session
**Feature 4: Token.** Built on the branch `feature/token`, and all 223 automated tests pass.
**Status: approved by the user on 2026-12-26.** Committed and pushed; see "Pending" for the pull request.

When the server marks an order as paid, it creates one token number in the same step. The order page shows
it in large text. The menu page has a "View your last order" link on the phone that placed the order.

**Not tested yet: a payment with real Razorpay test keys.** The tests and the practice server use a pretend Razorpay.

Features 1, 2 and 3 are approved and merged into `main` (pull requests #1, #2 and #3).

**User's decisions:** tokens start again at 1 each day at midnight India time (the restaurant is not open past
midnight), a token is a plain number, the menu links to the last order, and a separate practice server is used for testing.
Earlier: keys are added after the whole project is complete, and online payment only.

## 2. Files changed
| Files | Purpose |
|---|---|
| `specs/04-token/` | Requirements, workflow and tasks |
| `app/tokens.py` | Creates and reads token numbers |
| `app/schema.sql` | New table `tokens` |
| `app/routes/payments.py`, `orders.py` | `mark_as_paid` creates the token; the order page reads it |
| `order.html`, `menu.html`, `cart.js`, `cart_page.js`, `menu.js`, `style.css` | Token on the order page, and the last order link |
| `scripts/practice_server.py`, `practice_checkout.js` | Practice server with a pretend payment |
| `tests/test_tokens.py`, `test_browser_token.py`, `test_practice_server.py`, `test_db.py` | New and changed tests |
| `README.md` | How to run the practice server |

## 3. How to run and test
Run these in PowerShell inside the project folder. First-time setup is in `README.md`.
```
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m scripts.seed_data
.venv\Scripts\python -m pytest
.venv\Scripts\python run.py
```
Then open http://localhost:5000/ or scan `qr_codes\counter_qr.png` with a phone on the same Wi-Fi.

To pay and see a token without Razorpay keys, run the practice server and open http://127.0.0.1:5001/ on the computer:
```
.venv\Scripts\python -m scripts.practice_server
```

## 4. Pending
- [x] User approves Feature 4
- [ ] User creates and merges the pull request for `feature/token` on GitHub
- [ ] Update `main` on the computer and delete the local branch `feature/token`
- [ ] **After the whole project is complete:** the user adds the Razorpay test keys to `.env`. Then create one
      real test order, and test success, failure, a closed window and a refresh (tasks 3 and 19 in `specs/03-payment/tasks.md`)

Good to know:
- Repository: https://github.com/Prajna64/Project. `gh` is not installed, so the user creates and merges pull requests in the browser.
- The QR code contains the computer's Wi-Fi address. If it changes, update `BASE_URL` in `.env` and run `generate_qr` again. Do not print it until there is a permanent web address.
- The restaurant name and menu are sample data.
- `orders.public_id` is only for the order page link. It is not the token.
- An order is paid when `orders.status` is `paid`. Only `mark_as_paid` in `app/routes/payments.py` sets it, and only it creates tokens.
- Token numbers repeat every day. To find one order, use `token_date` (date in India) together with `token_number`.
- Restart a running server after changing Python code. Two copies can run on port 5000 at once on Windows, so stop the old one first.

## 5. Next feature
**Feature 5: Kitchen dashboard.** Shows paid orders with their tokens. Test it with the practice server.

## 6. Prompt for the next session
Use this only after Feature 4 is approved and merged:
```
Read CLAUDE.md and SESSION_HANDOFF.md completely. Check that Feature 4 is approved and merged into main, and that all tests pass. The Razorpay keys are postponed until the project is complete, so do not stop for them. If anything else is pending, tell me and stop.
In this session, work on ONLY Feature 5: Kitchen dashboard. Create requirements.md, workflow.md and tasks.md in specs/05-kitchen-dashboard/, show me a short summary, ask me anything that is unclear, and stop. Do not write code until I say "approved, start coding".
```
