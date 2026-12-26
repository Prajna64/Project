# Feature 4: Token - Tasks

Coding starts only after you say "approved, start coding".

## A. Before coding
- [x] 1. You answer the open questions in `requirements.md`
- [x] 2. Update the three spec files with your answers
- [x] 3. You say "approved, start coding"

## B. Database
- [x] 4. Add the `tokens` table to `app/schema.sql`, keeping existing data

## C. Server
- [x] 5. Write the function that creates the next token (AC6, AC7, AC9)
- [x] 6. Call it inside `mark_as_paid`, so "paid" and the token are saved together (AC1, AC4, AC5, AC8, AC10)
- [x] 7. Read the token in `show_order` in `app/routes/orders.py` (AC1, AC2)

## D. Pages
- [x] 8. Show the token on the paid order page and remove the "not ready yet" message (AC1, AC2)
- [x] 9. Update the CSS for the large number (AC12)
- [x] 10. Save the order link on the phone and show "View your last order" on the menu page (AC13)

## E. Validate
- [x] 11. Test the token functions with the fake Razorpay: success, failure and edge cases, including payments at the same moment and a new day (AC1 to AC11)
- [x] 12. Test the pages in a real browser (AC1, AC12, AC13)
- [x] 13. Write the practice server, and test that the real app never uses it
- [x] 14. Run all tests, including Features 1 to 3, and fix any failures
- [x] 15. Explain in simple English what each test checks
- [x] 16. Start the server and give you the link, steps and 3-4 test scenarios
- [x] 17. You test it and give feedback

## F. Finish
- [x] 18. You say "This feature is approved."
- [x] 19. Update `README.md` and `SESSION_HANDOFF.md`
- [ ] 20. Commit, push, create and merge the pull request, delete the branch, switch to `main`
