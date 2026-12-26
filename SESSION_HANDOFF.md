# Session Handoff

Read this file and `CLAUDE.md` (project rules) before doing anything.

## 1. Feature in this session
**Feature 1: Counter QR and Menu.** Built, and all automated tests pass.
**Status: approved by the user on 2026-12-26.** Committed on `feature/counter-qr-menu`; see "Pending" for GitHub.

A customer scans the one QR code near the billing counter and sees the menu.

**Changed by the user:** the first version had one QR code per table. This is now a self-service
restaurant with no tables. The token alone identifies an order, so do not add table numbers later.

## 2. Files created
| Files | Purpose |
|---|---|
| `specs/01-counter-qr-menu/` | Requirements, workflow and tasks |
| `run.py`, `app/__init__.py` | Start and set up the Flask app |
| `app/db.py`, `app/schema.sql` | Database connection and tables |
| `app/routes/menu.py` | The menu page (`/`) and the page for wrong links |
| `app/templates/`, `app/static/style.css` | Menu page, page not found and styles |
| `scripts/seed_data.py`, `scripts/generate_qr.py` | Load sample data, create the QR image |
| `tests/` | Tests for every function |
| `CLAUDE.md`, `README.md`, `requirements.txt`, `.env.example`, `.gitignore` | Rules, help and settings |

Not in git: `.env`, `.venv/`, `instance/restaurant.db`, `qr_codes/`.

## 3. How to run and test
Run these in PowerShell inside the project folder. First-time setup is in `README.md`.
```
.venv\Scripts\python -m pytest
.venv\Scripts\python run.py
```
Then scan `qr_codes\counter_qr.png` with a phone on the same Wi-Fi.

On the computer, open http://localhost:5000/

## 4. Pending
- [ ] User gives the link to an empty GitHub repository
- [ ] Push `main` and `feature/counter-qr-menu`, create and merge the pull request, delete the branch

Good to know:
- The user approved the feature but did not say whether the real phone scan was tried.
- The QR code contains the computer's Wi-Fi address. If it changes, update `BASE_URL` in `.env` and run `generate_qr` again. Do not print it until there is a permanent web address.
- The restaurant name and menu are sample data.
- GitHub CLI (`gh`) is not installed.

## 5. Next feature
**Feature 2: Cart and Order.** Add items, change quantities, and confirm. The order is saved as "pending payment". No payment or token yet.

## 6. Prompt for the next session
Use this only after Feature 1 is approved and merged:
```
Read CLAUDE.md and SESSION_HANDOFF.md completely. Check that Feature 1 is approved and merged into main, and that all tests pass. If not, tell me what is pending and stop.
In this session, work on ONLY Feature 2: Cart and Order. Create requirements.md, workflow.md and tasks.md in specs/02-cart-order/, show me a short summary, ask me anything that is unclear, and stop. Do not write code until I say "approved, start coding".
```
