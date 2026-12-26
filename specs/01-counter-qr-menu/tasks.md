# Feature 1: Counter QR and Menu - Tasks

Coding starts only after you say "approved, start coding".

## A. Project setup
- [x] 1. Create the virtual environment and `requirements.txt` (Flask, python-dotenv, qrcode with Pillow, pytest)
- [x] 2. Create `.env.example` with `BASE_URL` and `RESTAURANT_NAME`
- [x] 3. Create the basic Flask app: `run.py` and `app/__init__.py`

## B. Database
- [x] 4. Write `app/schema.sql` with the 2 database tables
- [x] 5. Write `app/db.py` to open and close the database connection
- [x] 6. Write `scripts/seed_data.py` to load the sample menu, safe to run twice (AC7)

## C. Menu page
- [x] 7. Add the menu page route `/` in `app/routes/menu.py` (AC2)
- [x] 8. Create the menu page with categories, prices and veg marks (AC3)
- [x] 9. Show "Not available" on unavailable items (AC4)
- [x] 10. Create the friendly page for wrong links (AC5)
- [x] 11. Add mobile-first CSS (AC6)

## D. QR codes
- [x] 12. Write `scripts/generate_qr.py` to save one labelled PNG for the counter (AC1)

## E. Validate
- [x] 13. Write automated tests for AC1 to AC5 and AC7
- [x] 14. Run all tests and fix any failures
- [x] 15. Check the page at 360 px width (AC6)
- [x] 15a. Test every function: success, failure and edge cases
- [ ] 16. You scan a QR code with a real phone on the same Wi-Fi (AC2, AC6)
- [x] 17. Write `README.md` with simple steps to run the project

## Change requested: self service, no tables
- [x] C1. Remove table numbers and table codes from the database, page and QR script
- [x] C2. Create one QR code for the billing counter
- [x] C3. Update the tests and documents, then re-run all tests

## F. Finish
- [x] 18. Explain what was built in simple English
- [x] 18a. You say "This feature is approved."
- [ ] 19. Commit, push to GitHub, create and merge the pull request, delete the branch, switch to `main`
