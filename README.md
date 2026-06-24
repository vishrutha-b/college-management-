# 🎓 College Management API

Secure, role-based REST API for a college management system built with **FastAPI + MongoDB**.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Framework | FastAPI |
| Database | MongoDB (Motor async driver + Beanie ODM) |
| Auth | JWT (python-jose) |
| Password Hashing | bcrypt (passlib) |
| Validation | Pydantic v2 |
| Server | Uvicorn |

---

## Quick Start

### 1. Prerequisites
- Python 3.11+
- MongoDB running locally (`mongodb://localhost:27017`)

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure environment
Copy `.env` and update `SECRET_KEY`:
```env
SECRET_KEY=your-super-secret-key-change-in-production
MONGODB_URL=mongodb://localhost:27017
DATABASE_NAME=college_db
ACCESS_TOKEN_EXPIRE_MINUTES=5
REFRESH_TOKEN_EXPIRE_MINUTES=60
```

### 4. Seed the database
```bash
python seed.py
```

### 5. Run the server
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 6. Open Swagger UI
```
http://localhost:8000/docs
```

---

## Test Credentials (after seeding)

| Name | Email | Password | Role | Subjects |
|---|---|---|---|---|
| Dr. Sharma | prof.sharma@college.edu | Prof@1234 | professor | maths, physics |
| Mr. Kumar | prof.kumar@college.edu | Prof@1234 | professor | social, history |
| Dr. Rao | hod.rao@college.edu | Hod@12345 | hod | — |
| Ms. Lakshmi | principal@college.edu | Principal@1 | principal | — |
| Prof. Reddy | dean@college.edu | Dean@1234 | dean | — |

---

## API Endpoints

### Auth

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/v1/register` | ❌ | Register new staff user |
| POST | `/v1/login` | ❌ | Login → access + refresh tokens |
| POST | `/v1/refresh` | ❌ | Refresh expired access token |
| POST | `/v1/logout` | ❌ | Revoke refresh token |

### Students

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/v1/student` | ✅ JWT | List students (role-filtered) |
| GET | `/v1/student/{id}` | ✅ JWT | Get specific student (role-filtered) |

### Admin

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/v1/admin/exceptions` | ✅ Tier 2 | Grant professor exception access |
| GET | `/v1/admin/exceptions` | ✅ Tier 2 | List all exceptions |
| DELETE | `/v1/admin/exceptions/{id}` | ✅ Tier 2 | Revoke exception |

---

## Role-Based Access Control

### Tier 1 — `professor` / `assistant`
```json
{
  "student_id": 1,
  "name": "Raju",
  "matched_subject": "maths",
  "result": "Pass"
}
```
- **Condition**: Only if the professor teaches one of the student's subjects
- **If not authorized**: `403 Forbidden` with message:
  > "You are not authorized to view student id 1. Contact admin to get the access."
- **Exception**: If an `AccessException` exists for this (user, student) pair → Tier 1 response is returned regardless of subject match

### Tier 2 — `principal` / `hod` / `chairman` / `dean`
```json
{
  "student_id": 1,
  "name": "Raju",
  "gender": "M",
  "blood_group": "A+",
  "course": "MPC",
  "result": "Pass",
  "subjects": ["maths", "physics", "chemistry"],
  "marks": "410/450",
  "fee": 30000,
  "discount_percent": 15.0,
  "year": 2024
}
```
- Can access **all students** regardless of subjects
- Bank account details are **never exposed** via any role API

---

## Authentication Flow

```
Register → POST /v1/register
         → Password hashed with bcrypt → stored in MongoDB

Login → POST /v1/login
      → Credentials verified → JWT tokens issued:
        • access_token  (5 min)
        • refresh_token (60 min, stored as hash in DB)

API Call → GET /v1/student/1
         → Header: Authorization: Bearer <access_token>
         → Token validated → role checked → filtered data returned

Token Expired → Backend returns 401
              → Frontend calls POST /v1/refresh with refresh_token
              → New access_token issued + refresh_token rotated

Logout → POST /v1/logout
       → Refresh token revoked in DB
```

---

## Security Features

| Feature | Implementation |
|---|---|
| Password storage | bcrypt hashing (never plain text) |
| Token auth | JWT with HS256 signature |
| Token expiry | 5min access / 60min refresh |
| Token revocation | Refresh tokens stored (hashed) in MongoDB |
| Token rotation | New refresh token issued on each refresh |
| Role guards | FastAPI dependency injection |
| RBAC | Field-level filtering per role tier |
| Timing attacks | bcrypt constant-time comparison |
