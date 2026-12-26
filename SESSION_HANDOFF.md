# Session Handoff

Read this file and `CLAUDE.md` (project rules) before doing anything.

## 1. Feature in this session
**Feature 3: Payment.** Built on the branch `feature/payment`, and all 188 automated tests pass.
**Status: approved by the user on 2026-12-26.** Committed and pushed; see "Pending" for the pull request.

The order page has a Pay button. The server creates a Razorpay order for the saved total, checks the
signature, asks Razorpay if the full amount was received, and only then marks the order as "paid".
There is no token yet.

**Not tested yet: a payment with real Razorpay test keys.** The tests use a fake Razorpay. `.env` has only
sample text in place of the keys, so tapping Pay shows "We could not reach the payment service".

Features 1 and 2 are approved and merged into `main` (pull requests #1 and #2).

**User's decisions:** keys are added after the whole project is complete, a sold-out item stops the payment,
an order can be paid for 30 minutes, online payment only, and the webhook comes later with a public address.

## 2. Files changed
| Files | Purpose |
|---|---|
| `specs/03-payment/` | Requirements, workflow and tasks |
| `app/razorpay_api.py` | The only file that talks to Razorpay and uses the secret key |
| `app/routes/payments.py` | Starts, verifies and checks a payment; marks the order as paid |
| `app/schema.sql` | New table `payments` |
| `app/static/payment.js`, `api.js` | Payment on the order page; `postJson`, moved here from `cart_page.js` |
| `app/__init__.py`, `app/routes/orders.py`, `order.html`, `cart.html`, `cart_page.js`, `style.css` | Changed for payment |
| `tests/test_razorpay_api.py`, `test_payments.py`, `test_browser_payment.py` | New tests |
| `tests/conftest.py`, `test_browser.py`, `test_db.py` | Fake Razorpay and shared browser setup |
| `requirements.txt`, `.env.example`, `README.md` | `razorpay` package and key names |

## 3. How to run and test
Run these in PowerShell inside the project folder. First-time setup is in `README.md`.
```
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m scripts.seed_data
.venv\Scripts\python -m pytest
.venv\Scripts\python run.py
```
Then open http://localhost:5000/ or scan `qr_codes\counter_qr.png` with a phone on the same Wi-Fi.

## 4. Pending
- [x] User approves Feature 3
- [ ] User creates and merges the pull request for `feature/payment` on GitHub
- [ ] Update `main` on the computer and delete the merged branches
- [ ] **After the whole project is complete:** the user adds the Razorpay test keys to `.env`. Then create one
      real test order, and test success, failure, a closed window and a refresh (tasks 3 and 19 in `specs/03-payment/tasks.md`)

Good to know:
- Repository: https://github.com/Prajna64/Project. `gh` is not installed, so the user creates and merges pull requests in the browser.
- The QR code contains the computer's Wi-Fi address. If it changes, update `BASE_URL` in `.env` and run `generate_qr` again. Do not print it until there is a permanent web address.
- The restaurant name and menu are sample data.
- `orders.public_id` is only for the order page link. It is not the token.
- An order is paid when `orders.status` is `paid`. Only `mark_as_paid` in `app/routes/payments.py` sets it.

## 5. Next feature
**Feature 4: Token.** Created once, only after verified payment. Until the keys are added, test it with the fake Razorpay.

## 6. Prompt for the next session
Use this only after Feature 3 is approved and merged:
```
Read CLAUDE.md and SESSION_HANDOFF.md completely. Check that Feature 3 is approved and merged into main, and that all tests pass. The Razorpay keys are postponed until the project is complete, so do not stop for them. If anything else is pending, tell me and stop.
In this session, work on ONLY Feature 4: Token. Create requirements.md, workflow.md and tasks.md in specs/04-token/, show me a short summary, ask me anything that is unclear, and stop. Do not write code until I say "approved, start coding".
```
