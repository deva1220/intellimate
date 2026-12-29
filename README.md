# IntelliMate (stage 2: chat with login)

1. Create the database: `createdb -U postgres intellimate` (or create it in pgAdmin)
2. `python -m venv venv`, then activate it
   (Windows: `venv\Scripts\activate`, Linux/macOS: `source venv/bin/activate`)
3. `pip install -r requirements.txt`
4. Copy `.env.example` to `.env`; add your database password and Groq API key
5. `flask --app app init-db`
6. `python app.py`, then open http://127.0.0.1:5000

Stage 2: add SECRET_KEY to `.env`, run `flask --app app init-db` again, then register. Run locally only.
