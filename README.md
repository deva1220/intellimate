# IntelliMate (stage 1: chat)

1. Create the database: `createdb -U postgres intellimate` (or create it in pgAdmin)
2. `python -m venv venv`, then activate it
   (Windows: `venv\Scripts\activate`, Linux/macOS: `source venv/bin/activate`)
3. `pip install -r requirements.txt`
4. Copy `.env.example` to `.env`; add your database password and Groq API key
5. `flask --app app init-db`
6. `python app.py`, then open http://127.0.0.1:5000

This stage has no login, so run it only on your own computer.
