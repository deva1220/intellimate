# IntelliMate – AI-Powered Personal Assistant

A web assistant built with Flask that can chat, answer questions from your PDFs and manage tasks.

## Features
- Register and log in; passwords are stored as hashes
- Chat with saved history, past chats list and chat deletion
- PDF question answering using RAG, showing the pages searched
- Add, view and update tasks by chatting (LLM tool calling)

## Tech stack
Python, Flask, PostgreSQL, pgvector, HTML, CSS, JavaScript, sentence-transformers
(`all-MiniLM-L6-v2`) and the Groq API (`openai/gpt-oss-120b`)

## How PDF answering works
1. Text is extracted from each page and split into overlapping chunks.
2. Each chunk is converted to an embedding and stored in pgvector.
3. A question is embedded and the closest chunks are retrieved.
4. The model receives those chunks and the question, and writes the answer.

## Setup
Requirements: Python 3, PostgreSQL with pgvector, and a Groq API key.
The commands below are for Windows.

1. Clone the repository and open its folder.
2. Create a database named `intellimate`.
3. Install the packages:
   ```
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
4. Copy `.env.example` to `.env` and fill in:
   - `DATABASE_URL`: your PostgreSQL connection string
   - `GROQ_API_KEY`: your Groq key
   - `LLM_MODEL`: the model name
   - `SECRET_KEY`: a long random string
5. Create the tables and start the app:
   ```
   flask --app app init-db
   python app.py
   ```
6. Open http://127.0.0.1:5000

The embedding model downloads on first use.

## Limitations
- Scanned PDFs are not supported.
- Answers can be wrong, so check important facts against the document.
- Vague follow-up questions may retrieve the wrong text.
- Relevant PDF text and task details are sent to Groq.
- Uploaded PDFs cannot yet be deleted from the app.
- Runs locally in development mode; not yet deployed.
