# 🏦 BFSI Complaints Management System

This is a FastAPI-driven, AI-powered classification engine for banking operations, featuring real-time telemetry, automated PII masking, LLM routing, and a native Gradio dashboard.

## 🛠️ Prerequisites
Before starting, ensure the new machine has the following installed:
1. **Python 3.10+**
2. **PostgreSQL** (Running on port `5432`)
3. **Redis** (Running on port `6379`)
 *(Alternatively, you can run Postgres and Redis easily via Docker)*

---

## 🚀 Setup Instructions

### Step 1: Set up the Database & Redis
Ensure your local PostgreSQL and Redis servers are running. You will need to create an empty database in PostgreSQL for the application to connect to.
```sql
-- Run this in your Postgres console (psql)
CREATE DATABASE bfsidb;
CREATE USER admin WITH PASSWORD 'supersecret';
GRANT ALL PRIVILEGES ON DATABASE bfsidb TO admin;
```
Step 2: Navigate to the Project

Open your terminal and navigate to the folder containing the project code.
Bash
```
cd path/to/bfsi_core_service
```

Step 3: Create and Activate the Virtual Environment

It is highly recommended to isolate the project dependencies using a virtual environment (.venv).

1. Create the virtual environment:
Bash

`python3 -m venv .venv`

2. Activate the virtual environment:

    Linux/macOS (Bash/Zsh):
    Bash

    source .venv/bin/activate

    Linux/macOS (Fish shell):
    Code snippet

    source .venv/bin/activate.fish

    Windows (Command Prompt):
    DOS

    `.venv\Scripts\activate.bat`

    Windows (PowerShell):
    PowerShell

    .\.venv\Scripts\Activate.ps1

(You will know it worked if you see (.venv) at the beginning of your terminal prompt).
Step 4: Install Dependencies

Install the required packages using pip:
Bash

pip install fastapi uvicorn sqlalchemy asyncpg redis pyjwt passlib bcrypt gradio httpx pydantic pydantic-settings pandas

Step 5: Configure Environment Variables

Create a file named .env in the root of your project directory and paste the following configuration. Update the database URL if your local Postgres credentials differ.
Ini, TOML

# .env
```
ENV=local

# Database URLs
DATABASE_URL=postgresql://admin:supersecret@localhost:5432/bfsidb
REDIS_URL=redis://localhost:6379/0

# Security Secrets (Change these in production!)

ENCRYPTION_KEY=super_secret_pgcrypto_key_change_me_in_prod
JWT_SECRET=super_secret_jwt_key_change_me_in_prod


# AI Mock Config
`VLLM_API_KEY=mock_key_for_now`
```
Step 6: Start the Application

Because we configured the application lifecycle (lifespan) in main.py to auto-create the database tables on startup, you do not need to run manual migrations for local testing.

Start the Uvicorn server:
Bash

`uvicorn main:app --host 127.0.0.1 --port 8000 --reload`

🎮 Accessing the System

Once Uvicorn says Application startup complete, open your web browser and navigate to:
👉 http://127.0.0.1:8000
User Personas & Testing

1. Standard User (Submit Complaint Tab)

    To test the complaint form, you need a standard user JWT. Generate one by opening a second terminal window (with the .venv activated) and running:
    Bash
```
    python -c 'from core.security import create_access_token; print("\n--- MOCK JWT ---\n" + create_access_token({"user_id": "CUST-9921", "role": "standard"}))'
```
    Paste this token into the "Mock JWT" field to bypass authentication for form submissions.

2. Department Admin (Queue & Resolutions)

    Go to the Department Admin tab.
```
    Username: retail

    Password: password123

    This logs you into the Retail Support silo, allowing you to view their specific data table and resolve tickets.
```
3. Super Admin (Global Telemetry)

    Go to the Super Admin tab.
```
    Username: admin

    Password: password123

    This gives you real-time streaming access to all complaints across the entire system.
```