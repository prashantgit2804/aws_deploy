# MyApp Demo

A deliberately simple app (register, log in, upload/download/delete files) used to teach
**how to deploy on AWS**: EC2 + Nginx, RDS MySQL, S3, IAM role, Security Groups, CloudWatch + SNS.

- Deploying to AWS: we do it together, step by step, in the lecture.
- Locally the app uses **SQLite** (`backend/myapp.db`) and a local **`backend/uploads/`** folder,
  so you need no AWS account to run it.

## Run locally

You need Python 3.12 and Node.js 20+.

```
# backend
cd backend && python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt && cp .env.example .env
uvicorn app.main:app --reload --port 8001   # the Vite proxy (frontend/vite.config.js) points here

# frontend (new terminal)
cd frontend && npm install && npm run dev   # http://localhost:5173
```

Open http://localhost:5173, register, log in and upload a file.
Check the backend at http://localhost:8001/api/health — locally it shows `"storage": "local"`.

## Run locally with MySQL (instead of SQLite)

This is the "before AWS" demo: the app talks to a MySQL **service running on your own laptop**.
Later, on AWS, the only difference is that RDS runs MySQL for us.

```
# 1. Check the MySQL service is running (it is a systemd service, like our backend on EC2)
systemctl status mysql

# 2. Create the database and a user for the app (choose your own password)
sudo mysql -e "CREATE DATABASE IF NOT EXISTS myappdb;
  CREATE USER IF NOT EXISTS 'myapp'@'localhost' IDENTIFIED BY 'choose-a-password';
  GRANT ALL PRIVILEGES ON myappdb.* TO 'myapp'@'localhost';"

# 3. In backend/.env set:
#    DB_HOST=127.0.0.1
#    DB_USER=myapp
#    DB_PASSWORD=choose-a-password

# 4. Restart the backend — the tables are created automatically, and
#    http://localhost:8001/api/health still shows "database": "ok"
mysql -u myapp -p myappdb -e "SHOW TABLES; SELECT id, name, email FROM users;"
```

## Switching to AWS

Only `backend/.env` changes — the code is identical everywhere:

| Setting | Laptop (SQLite) | Laptop (MySQL service) | AWS |
| --- | --- | --- | --- |
| `APP_ENV` | `development` | `development` | `production` |
| `DB_HOST` | *(empty)* | `127.0.0.1` | RDS endpoint `myapp-db.xxxx.ap-south-1.rds.amazonaws.com` |
| `DB_USER` / `DB_PASSWORD` | — | `myapp` / your local password | `admin` / RDS master password |
| `S3_BUCKET` | *(empty → `uploads/` folder)* | *(empty → `uploads/` folder)* | your bucket name |
| `JWT_SECRET` | anything (a fallback is used) | anything (a fallback is used) | a long random string (**required**) |
| `CORS_ORIGINS` | `http://localhost:5173` | `http://localhost:5173` | *(empty — Nginx serves one origin)* |

**No AWS access keys** anywhere — on EC2 the IAM role provides them.
