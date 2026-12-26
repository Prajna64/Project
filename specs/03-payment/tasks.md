# Feature 3: Payment - Tasks

Coding starts only after you say "approved, start coding".

## A. Before coding
- [x] 1. You answer the open questions in `requirements.md`
- [x] 2. Update the three spec files with your answers
- [ ] 3. You put the Razorpay test keys in `.env` (never in chat or Git) - **postponed by the user until the whole project is complete**
- [x] 4. You say "approved, start coding"

## B. Settings and database
- [x] 5. Add the `razorpay` package, and the key names to `.env.example`
- [x] 6. Read the keys in `app/__init__.py`, and refuse missing or live keys (AC10)
- [x] 7. Add the `payments` table to `app/schema.sql`, keeping existing data

## C. Server
- [x] 8. Write `app/razorpay_api.py`: create a Razorpay order, check a signature, get the payments of an order (AC2, AC4, AC9)
- [x] 9. Write the function that starts a payment or reuses the existing one, with the 30-minute and sold-out checks (AC2, AC7, AC14, AC15)
- [x] 10. Write the function that checks the payment and marks the order paid (AC3, AC5, AC7, AC15)
- [x] 11. Add the three routes in `app/routes/payments.py` (AC4, AC8, AC9, AC12)

## D. Page
- [x] 12. Update the order page for unpaid and paid orders (AC1)
- [x] 13. Write `app/static/payment.js`: open the window, handle success, failure, closing and lost internet (AC6, AC8)
- [x] 14. Update the CSS (AC13)

## E. Validate
- [x] 15. Test every server function with a fake Razorpay: success, failure and edge cases, including fake signatures and wrong amounts
- [x] 16. Test the page in a real browser with a fake payment window (AC6, AC8, AC13)
- [x] 17. Check that the Key Secret is not in any page, reply or Git file (AC11)
- [x] 18. Run all tests, including Features 1 and 2, and fix any failures
- [ ] 19. Create one real Razorpay test order with your keys, to check that the connection works - **postponed until the keys are added**
- [x] 20. Explain in simple English what each test checks
- [x] 21. Start the server and give you the link, steps and 3-4 test scenarios
- [x] 22. You test it on the computer and on a phone, and give feedback (without a real payment, because the keys are postponed)

## F. Finish
- [x] 23. You say "This feature is approved."
- [x] 24. Update `README.md` and `SESSION_HANDOFF.md`
- [ ] 25. Commit, push, create and merge the pull request, delete the branch, switch to `main`
