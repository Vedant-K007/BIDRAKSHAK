# BidRakshak AI — FastAPI Backend

## Local Development Setup

### 1. Create Virtual Environment
```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 2. Install Dependencies
```powershell
pip install -r requirements.txt
```

### 3. Configure PostgreSQL
Ensure PostgreSQL 17 is running, then create the application and test databases:
```sql
CREATE DATABASE bidrakshak;
CREATE DATABASE bidrakshak_test;
```

### 4. Configure Environment Variables
```powershell
copy .env.example .env
# Edit backend/.env with your PostgreSQL credentials and a strong JWT_SECRET_KEY
```

### 5. Run Alembic Migrations
```powershell
alembic upgrade head
```

### 6. Start FastAPI
```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 7. Open Swagger Documentation
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- OpenAPI JSON: http://localhost:8000/openapi.json

### 8. Run Backend Tests
```powershell
pytest tests
```
(Tests use an isolated test database and never touch the development database.)

