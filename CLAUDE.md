# Project rules

QR self-ordering system for a self-service restaurant. There is ONE QR code near the billing
counter and no table numbers: the token alone identifies an order. Stack: Python Flask, SQLite, HTML/CSS/JavaScript,
Razorpay test mode. The user is a fresher: keep code simple and explain things in simple English.

**Start of every session:** read `SESSION_HANDOFF.md` first.

## Features, in order
1. Counter QR and menu
2. Cart and order (saved as "pending payment")
3. Payment (Razorpay test mode, verified on the server)
4. Token (created once, only after verified payment)
5. Kitchen dashboard

## Workflow for each feature
1. Build only ONE feature per session. Never start the next feature in the same session.
2. Update `main`, then create the branch `feature/<name>`.
3. Write `requirements.md`, `workflow.md` and `tasks.md` in `specs/<number>-<name>/`.
   Show a short summary, ask any questions, and stop. Do not assume answers.
4. Write code only after the user says "approved, start coding".
5. Test every function: success, failure and edge cases. Run the tests, show the result and say
   in simple English what each test checks. Fix failures first. A feature is not completed
   while any test fails.
6. Start the server. Give the exact link, step-by-step instructions with expected results,
   and 3-4 test scenarios. Then stop and wait for feedback.
7. If changes are requested: make only those changes, update and re-run the tests, give the link again.
8. The feature is finished only when the user says "This feature is approved."
   Then commit, push, and create and merge the pull request.
9. Before the session ends, update `SESSION_HANDOFF.md`: feature completed, files changed, how to run
   and test, what is pending, next feature, and the exact prompt for the next session.

## Code rules
- Calculate prices and totals on the server. Never trust amounts sent by the phone.
- Store money in paise as whole numbers.
- Keep keys in `.env` and never commit it.
