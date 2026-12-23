# Setup guide — Windows 11

1. Install Python 3.11+, Node.js 20+, Git and Docker Desktop.
2. Open the `MILTRACK` folder in VS Code.
3. Start PostgreSQL using `docker compose up -d db` from the project root.
4. In a terminal, enter `backend`, create and activate `.venv`, install `requirements.txt`, and copy `.env.example` to `.env`.
5. Create database tables and run `python seed.py`.
6. Start Flask using `python app.py`.
7. In a second terminal, enter `frontend`, run `npm install`, then `npm run dev`.
8. Browse to `http://localhost:5173` and sign in with a demo account from the README.

The frontend Vite proxy sends API requests to Flask at `127.0.0.1:5000`. If a local PostgreSQL service is used instead of Docker, update `DATABASE_URL` in `backend/.env`.
