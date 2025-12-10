# 🛍️ ShopBot - Telegram + FastAPI Store Bot

ShopBot is a learning project that combines a **Telegram bot** and a **FastAPI backend** with PostgreSQL database.  
The bot allows users to browse the product catalog, add items to the cart, edit them, and manage orders.

---

## 🚀 Tech Stack
- [Python 3.13](https://www.python.org/)  
- [FastAPI](https://fastapi.tiangolo.com/) - backend API  
- [PostgreSQL](https://www.postgresql.org/) - database  
- [SQLAlchemy](https://www.sqlalchemy.org/) + [Databases](https://www.encode.io/databases/) — DB interaction  
- [Aiogram](https://docs.aiogram.dev/) - Telegram bot  
- [Docker](https://www.docker.com/) + `docker-compose` - infrastructure (DB + backend)

---

## 📂 Project Structure
```bash
.
├── app/               # Backend (FastAPI, models, CRUD, routers)
├── bot.py             # Telegram bot (aiogram)
├── main.py            # FastAPI entry point
├── .env.example       # Example environment configuration
├── requirements.txt   # Python dependencies
└── docker-compose.yml # Docker services (Postgres + Backend)


# 🔧 Installation & Setup Guide — ShopBot
In this part of the document I will describe the step-by-step process of installing and running the **ShopBot** project locally (Telegram + FastAPI Store Bot).

---

# 📥 1. Clone the repository

```bash
git clone https://github.com/<your-org>/<your-repo>.git
cd <your-repo>

# 2. Create and activate a virtual environment

macOS / Linux:
```bash
python3 -m venv venv
source venv/bin/activate

Windows:
```PowerShell
python -m venv venv
.\venv\Scripts\activate

# 📦 3. Install dependencies

```bash
pip install -r requirements.txt

# ⚙️ 4. Configure environment variables

cp .env.example .env

You will then need to Fill in the .env file:
	•	BOT_TOKEN — your Telegram bot token
	•	API_URL — FastAPI server address (e.g., http://127.0.0.1:8000)
	•	DATABASE_URL — PostgreSQL connection string

# 🐘 5. Run PostgreSQL via Docker

```bash
docker-compose up -d

# 🚀 6. Run the backend (FastAPI)

```bash
uvicorn app.main:app --reload

At this step, the server will be available at http://127.0.0.1:8000, and the Swagger API documentation will be available at http://127.0.0.1:8000/docs.

# 🤖 7. Run the Telegram bot

Open the separate terminal window.
Ensure that the virtual environment is activated in this window as well (step 2).

```bash
python bot.py

---

# Useful Commands ☟
# 1. Stop Docker containers
```bash
docker-compose down

# 2. Recreate virtual environment
```bash
rm -rf venv
python3 -m venv venv




That's It! After you've gone through all these steps, your Telegram Bot should be running.
You can verify that your bot is running by sending the /start command in the chat with the bot that you have specifically set up.
You can also check the API response in the browser by reaching http://127.0.0.1:8000/products.


Important!!!
	•	.env must not be committed to GitHub (already added to .gitignore).
	•	Use .env.example as a template for your environment variables.
	•	Tested on macOS (Python 3.13.3).
