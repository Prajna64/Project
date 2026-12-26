# Feature 6: Takeaway Charge and GST on the Bill - Tasks

Coding was approved on 2026-12-26.

## A. Before coding
- [x] 1. You answer the open questions in `requirements.md`
- [x] 2. Update the three spec files with your answers
- [x] 3. You say "approved, start coding"

## B. Database
- [x] 4. Add the `order_bills` table to `app/schema.sql`, keeping existing data (AC10, AC11)

## C. Server
- [x] 5. Create `app/bill.py` with the charge, the marked sample GST values and the calculation (AC1, AC2, AC8)
- [x] 6. Return the items total and the takeaway charge from `/api/cart` (AC1, AC2, AC6, AC12)
- [x] 7. Save the new total and the bill with the order (AC1, AC5, AC6, AC10, AC13)
- [x] 8. Send the saved bill to the order page (AC7, AC11)

## D. Pages
- [x] 9. Cart page: move the choice above the total, show the charge, and update when the choice changes (AC2, AC3, AC4)
- [x] 10. Order page: show the bill and the sample note (AC7, AC9, AC11)
- [x] 11. CSS for the bill on a phone (AC14)

## E. Validate
- [x] 12. Test the server functions: success, failure and edge cases, such as rounding (AC1, AC2, AC5 to AC8, AC10 to AC13)
- [x] 13. Test the pages in a real browser (AC3, AC4, AC7, AC9, AC14)
- [x] 14. Update the old tests that expect a takeaway order without the charge
- [x] 15. Run all tests, including Features 1 to 5, and fix any failures
- [x] 16. Explain in simple English what each test checks
- [x] 17. Start the practice server and give you the link, steps and 3-4 test scenarios
- [x] 18. You test it and give feedback

## F. Finish
- [x] 19. You say "This feature is approved."
- [x] 20. Update `README.md` and `SESSION_HANDOFF.md`, including the GST values the owner must confirm
- [ ] 21. Commit and push, then you create and merge the pull request on GitHub
