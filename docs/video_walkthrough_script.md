# MILTRACK walkthrough recording script (3–5 minutes)

**0:00–0:30 — Introduction**  
Introduce MILTRACK as an academic asset inventory and logistics prototype. Mention the React/Vite frontend, Flask REST API, PostgreSQL database and server-side role checks. State that the dataset is fictional.

**0:30–1:10 — Login and role access**  
Sign in as `admin@miltrack.local`. Show the dashboard and explain that the administrator can access all demonstration bases and user management. Sign out and sign in as `commander@miltrack.local`; show that the commander is scoped to North Base. Sign in as `logistics@miltrack.local`; show that purchases and transfers are available while assignment, expenditure and user-management functions are not.

**1:10–2:00 — Dashboard and inventory**  
Apply the date and equipment filters. Explain opening balance, purchases, transfer-in, transfer-out, net movement, closing physical balance, assigned stock and expenditure. Click Net Movement to show the detailed movement breakdown. Open Inventory and explain that active assignments reduce available quantity but do not reduce physical closing balance.

**2:00–3:10 — Core transaction flows**  
Create a fictional purchase for North Base. Refresh the dashboard and show the updated quantity. Create a transfer from North Base to Central Base using a quantity within the available balance. Explain that the backend writes paired transfer-out and transfer-in ledger entries in one database transaction. Create an assignment as the commander and mark it returned. Record a small fictional expenditure and show the resulting stock change.

**3:10–4:00 — Audit and security**  
Open Audit Logs as the administrator or commander. Show the recorded action, user, module, base and timestamp. Explain that the API checks the JWT identity, role and base scope on protected endpoints; hiding a navigation item is not the security control.

**4:00–4:30 — Architecture and setup**  
Briefly show the `frontend`, `backend`, `database` and `docs` folders. Point out `database/schema.sql`, `backend/seed.py`, `.env.example` and the README run instructions. Finish by noting the prototype limitations and that only fictional sample data is used.

**Recording note:** Record the actual running application in your own desktop capture software. Do not present this script as a recorded video.
