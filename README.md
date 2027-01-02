# QR Self-Ordering System

Self-service restaurant: customers scan one QR code near the billing counter, choose items, confirm an order, pay with Razorpay (test mode) and get a token number.
Kitchen staff see the paid orders on a dashboard and mark their progress.

## Run the project (Windows PowerShell)

1. Create the virtual environment and install the packages:
   ```
   python -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env`. Set `BASE_URL` to your computer's Wi-Fi address.
   Run `ipconfig` and look for "IPv4 Address" under Wi-Fi.
   For payments, also add your Razorpay **test** keys. Without them, everything except payment works.
   For the kitchen dashboard, also fill `KITCHEN_PASSWORD` and `SECRET_KEY`. Without them, the dashboard stays closed.
   Restart the app after changing `.env`.
3. Load the sample data and create the QR image:
   ```
   .venv\Scripts\python -m scripts.seed_data
   .venv\Scripts\python -m scripts.generate_qr
   ```
4. Start the app (press Ctrl+C to stop it):
   ```
   .venv\Scripts\python run.py
   ```
5. Connect your phone to the same Wi-Fi and scan `qr_codes/counter_qr.png`.

After downloading new code, run steps 1 (second command) and 3 again. This adds new packages and database tables, and keeps your existing data.

## Run the project (Mac)
Run these in Terminal, inside the project folder:
1. Create the virtual environment and install the packages:
   ```
   python3 -m venv .venv
   .venv/bin/python -m pip install -r requirements.txt
   ```
2. Copy the settings file with `cp .env.example .env`, then open `.env` and change:
   - `PORT=5050`, because AirPlay on a Mac often uses port 5000
   - `BASE_URL=http://<your Wi-Fi address>:5050`. Run `ipconfig getifaddr en0` to see the address.
   - The Razorpay and kitchen values, as explained in step 2 for Windows
3. Load the sample data, create the QR image and start the app (press Control+C to stop it):
   ```
   .venv/bin/python -m scripts.seed_data
   .venv/bin/python -m scripts.generate_qr
   .venv/bin/python run.py
   ```
4. Open http://localhost:5050/ or scan `qr_codes/counter_qr.png` with a phone on the same Wi-Fi.

In the rest of this file, use `.venv/bin/python` instead of `.venv\Scripts\python`, and your own port instead of 5000.

## Kitchen dashboard
Open http://localhost:5000/kitchen and log in with the kitchen password. Tap "Turn on sound" to hear a beep for each new order.
Keep the screen awake and the page in front, because browsers slow down hidden pages.

## Takeaway charge and GST
The takeaway charge, GST rate and GSTIN are at the top of `app/bill.py`. Restart the app after changing them. Old bills do not change.
**The GST values are samples.** The owner or accountant must confirm them before real customers use the app.

## New Wi-Fi address
If your Wi-Fi address changes, update `BASE_URL` and run `generate_qr` again.

## Practice without Razorpay keys
```
.venv\Scripts\python -m scripts.practice_server
```
Open http://127.0.0.1:5001/ on the same computer. Payments are pretend, and it uses its own database (`instance/practice.db`).
The practice kitchen is at http://127.0.0.1:5001/kitchen, and its password is `practice-kitchen`.
The real app never uses it.

## Run the tests
```
.venv\Scripts\python -m pytest
```
The page tests run in a hidden Microsoft Edge window. If Edge is not installed, they use Google Chrome.

## Folders
| Folder | What is inside |
|---|---|
| `specs/` | Requirements, workflow and tasks for each feature |
| `app/` | The Flask app: routes, pages, styles and database code |
| `scripts/` | Load sample data, create the QR image and run the practice server |
| `tests/` | Automated tests |
