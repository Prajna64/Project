# QR Self-Ordering System

Self-service restaurant: customers scan one QR code near the billing counter to see the menu.
Cart, payment, token and kitchen features will be added one at a time.

## Run the project (Windows PowerShell)

1. Create the virtual environment and install the packages:
   ```
   python -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env`. Set `BASE_URL` to your computer's Wi-Fi address.
   Run `ipconfig` and look for "IPv4 Address" under Wi-Fi.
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

If your Wi-Fi address changes, update `BASE_URL` and run `generate_qr` again.

## Run the tests
```
.venv\Scripts\python -m pytest
```

## Folders
| Folder | What is inside |
|---|---|
| `specs/` | Requirements, workflow and tasks for each feature |
| `app/` | The Flask app: routes, pages, styles and database code |
| `scripts/` | Load sample data and create the QR image |
| `tests/` | Automated tests |
