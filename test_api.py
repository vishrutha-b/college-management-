"""
Full API test suite for the College Management API.
Run with: python test_api.py
"""

import urllib.request
import json
import sys

BASE = "http://localhost:8000"
PASS = "[PASS]"
FAIL = "[FAIL]"


def post(path, data, headers=None):
    h = {"Content-Type": "application/json"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(
        BASE + path,
        json.dumps(data).encode(),
        headers=h,
        method="POST",
    )
    try:
        return json.loads(urllib.request.urlopen(req).read()), None
    except urllib.error.HTTPError as e:
        return None, (e.code, json.loads(e.read()))


def get(path, token):
    req = urllib.request.Request(
        BASE + path, headers={"Authorization": f"Bearer {token}"}
    )
    try:
        return json.loads(urllib.request.urlopen(req).read()), None
    except urllib.error.HTTPError as e:
        return None, (e.code, json.loads(e.read()))


def delete(path, token):
    req = urllib.request.Request(
        BASE + path,
        headers={"Authorization": f"Bearer {token}"},
        method="DELETE",
    )
    try:
        return json.loads(urllib.request.urlopen(req).read()), None
    except urllib.error.HTTPError as e:
        return None, (e.code, json.loads(e.read()))


results = []


def check(label, condition, detail=""):
    tag = PASS if condition else FAIL
    msg = f"{tag} {label}"
    if detail:
        msg += f": {detail}"
    print(msg)
    results.append(condition)
    return condition


# ─────────────────────────────────────────────────────────────
print()
print("=" * 60)
print("  COLLEGE API - FULL TEST SUITE")
print("=" * 60)

# ─── HEALTH ──────────────────────────────────────────────────
print("\n--- HEALTH ---")
req = urllib.request.urlopen(BASE + "/health")
h = json.loads(req.read())
check("Health endpoint", h.get("status") == "healthy", str(h))

# ─── AUTH TESTS ──────────────────────────────────────────────
print("\n--- AUTH ---")

# 1. Register new professor
import time
unique_email = f"bio.prof.{int(time.time())}@college.edu"

resp, err = post(
    "/v1/register",
    {
        "name": "Test Bio Prof",
        "email": unique_email,
        "password": "BioProf@123",
        "confirm_password": "BioProf@123",
        "role": "professor",
        "subjects": ["biology"],
    },
)
check("Register new professor", resp and resp.get("role") == "professor",
      resp.get("email") if resp else str(err))

# 2. Duplicate email -> 409
resp2, err2 = post(
    "/v1/register",
    {
        "name": "Dup",
        "email": unique_email,
        "password": "BioProf@123",
        "confirm_password": "BioProf@123",
        "role": "professor",
    },
)
check("Duplicate email -> 409", err2 and err2[0] == 409)

# 3. Password mismatch -> 422
resp3, err3 = post(
    "/v1/register",
    {
        "name": "Bad",
        "email": "bad@college.edu",
        "password": "Test@123",
        "confirm_password": "Diff@123",
        "role": "professor",
    },
)
check("Password mismatch -> 422 error", err3 is not None)

# 4. Weak password (no uppercase) -> 422
resp4, err4 = post(
    "/v1/register",
    {
        "name": "Weak",
        "email": "weak@college.edu",
        "password": "weakpass@1",
        "confirm_password": "weakpass@1",
        "role": "professor",
    },
)
check("Weak password (no uppercase) -> 422", err4 is not None)

# 5. Login valid credentials
resp, err = post(
    "/v1/login",
    {"email": "prof.sharma@college.edu", "password": "Prof@1234"},
)
ok = resp and "access_token" in resp and "refresh_token" in resp
check("Login valid creds -> access+refresh tokens", ok)
tok_maths = resp["access_token"] if ok else ""
ref_maths = resp["refresh_token"] if ok else ""

# 6. Login wrong password -> 401
resp, err = post(
    "/v1/login",
    {"email": "prof.sharma@college.edu", "password": "WRONGPASS"},
)
check("Login wrong password -> 401", err and err[0] == 401)

# 7. Refresh token -> new access token
resp, err = post("/v1/refresh", {"refresh_token": ref_maths})
ok = resp and "access_token" in resp
check("Refresh token -> new access token", ok)
# Use new tokens
if ok:
    tok_maths = resp["access_token"]
    new_ref = resp["refresh_token"]
else:
    new_ref = ref_maths

# 8. Logout -> revoke refresh token
resp, err = post("/v1/logout", {"refresh_token": new_ref})
ok = resp and "message" in resp
check("Logout -> token revoked", ok, resp.get("message") if resp else str(err))

# 9. Revoked refresh token -> 401
resp, err = post("/v1/refresh", {"refresh_token": new_ref})
check("Revoked refresh token -> 401", err and err[0] == 401,
      err[1]["detail"] if err else "")

# ─── RE-LOGIN for remaining tests ────────────────────────────
resp, _ = post("/v1/login", {"email": "prof.sharma@college.edu", "password": "Prof@1234"})
tok_maths = resp["access_token"]

resp, _ = post("/v1/login", {"email": "prof.kumar@college.edu", "password": "Prof@1234"})
tok_social = resp["access_token"]

resp, _ = post("/v1/login", {"email": "hod.rao@college.edu", "password": "Hod@12345"})
tok_hod = resp["access_token"]

resp, _ = post("/v1/login", {"email": "principal@college.edu", "password": "Principal@1"})
tok_principal = resp["access_token"]

resp, _ = post("/v1/login", {"email": "dean@college.edu", "password": "Dean@1234"})
tok_dean = resp["access_token"]

# ─── TIER 1 — professor/assistant ────────────────────────────
print("\n--- STUDENT ACCESS (Tier 1 - professor/assistant) ---")

# 10. Maths prof -> MPC student (Raju) -> 200 limited fields only
data, err = get("/v1/student/1", tok_maths)
ok = (
    data is not None
    and "matched_subject" in data
    and data["matched_subject"] in ["maths", "physics"]
    and data["result"] == "Pass"
    and "fee" not in data           # fee must NOT be visible
    and "bank_account" not in data  # bank must NOT be visible
)
check("Maths Prof -> Raju(MPC/maths) -> 200 limited fields", ok, str(data))

# 11. Maths prof -> CEC student Priya (no overlap) -> 403
data, err = get("/v1/student/5", tok_maths)
ok = err and err[0] == 403 and "not authorized" in err[1]["detail"].lower()
check("Maths Prof -> Priya(CEC/no-overlap) -> 403", ok,
      err[1]["detail"] if err else str(data))

# 12. Social prof -> Raju (MPC/maths) -> 403
data, err = get("/v1/student/1", tok_social)
ok = err and err[0] == 403
check("Social Prof -> Raju(MPC/maths) -> 403", ok,
      err[1]["detail"] if err else str(data))

# 13. Social prof -> list students -> empty list (no subject overlap)
data, err = get("/v1/student", tok_social)
ok = data is not None and data["total"] == 0
check("Social Prof -> list students -> empty (no overlap)", ok,
      str(data["total"]) if data else str(err))

# 14. Maths prof -> list students -> only MPC students (Raju, Ravi, Rani, Ram has physics overlap)
data, err = get("/v1/student", tok_maths)
ok = data is not None and data["total"] >= 3  # Raju, Ravi, Rani (all have maths/physics)
check("Maths Prof -> list students -> MPC students visible", ok,
      f"visible={data['total']}" if data else str(err))

# 15. No token -> 403
req0 = urllib.request.Request(BASE + "/v1/student/1")
try:
    urllib.request.urlopen(req0)
    ok = False
except urllib.error.HTTPError as e:
    ok = e.code == 403
check("No auth token -> 403", ok)

# 16. Invalid/garbage token -> 401
data, err = get("/v1/student/1", "garbage.token.here")
check("Garbage token -> 401", err and err[0] == 401)

# 17. Non-existent student -> 404
data, err = get("/v1/student/999", tok_maths)
check("Non-existent student -> 404", err and err[0] == 404)

# ─── TIER 2 — principal/hod/chairman/dean ────────────────────
print("\n--- STUDENT ACCESS (Tier 2 - hod/principal/dean) ---")

# 18. HOD -> Rani (Fail) -> full profile visible, no bank
data, err = get("/v1/student/3", tok_hod)
ok = (
    data is not None
    and data["result"] == "Fail"
    and "fee" in data
    and "discount_percent" in data
    and "marks" in data
    and "bank_account" not in data  # bank MUST NOT be visible
)
check("HOD -> Rani(MPC/Fail) -> full profile, no bank", ok, str(data))

# 19. HOD -> list all students -> total 5 (seeded)
data, err = get("/v1/student", tok_hod)
ok = data and data["total"] == 5
check("HOD -> list all -> 5 students", ok,
      f"total={data['total']}" if data else str(err))

# 20. Principal -> Ram (BiPC) -> 200 with course field
data, err = get("/v1/student/4", tok_principal)
ok = data and data.get("course") == "BiPC" and "bank_account" not in data
check("Principal -> Ram(BiPC) -> full profile", ok,
      f"course={data.get('course')}" if data else str(err))

# 21. Dean -> list all -> 5 (Tier 2 sees all)
data, err = get("/v1/student", tok_dean)
ok = data and data["total"] == 5
check("Dean -> list all -> 5 students", ok,
      str(data["total"]) if data else str(err))

# 22. HOD -> Priya (CEC/commerce) -> 200 even though commerce
data, err = get("/v1/student/5", tok_hod)
ok = data and data["name"] == "Priya"
check("HOD -> Priya(CEC/commerce) -> 200 (Tier 2 unrestricted)", ok,
      str(data.get("name")) if data else str(err))

# ─── EXCEPTION LIST TESTS ────────────────────────────────────
print("\n--- EXCEPTION LIST ---")

# 23. Tier 1 (maths prof) cannot access admin exception route -> 403
data, err = get("/v1/admin/exceptions", tok_maths)
check("Tier1 prof -> admin/exceptions -> 403", err and err[0] == 403)

# 24. HOD can list exceptions -> 200
data, err = get("/v1/admin/exceptions", tok_hod)
check("HOD -> admin/exceptions -> 200", data is not None, str(type(data)))

# 25. Invalid user_id in exception grant -> 404
data, err = post(
    "/v1/admin/exceptions",
    {"user_id": "000000000000000000000000", "student_id": 1, "note": "test"},
    headers={"Authorization": f"Bearer {tok_hod}"},
)
check("Exception grant invalid user_id -> 404", err and err[0] == 404,
      err[1]["detail"] if err else str(data))

# ─── SUMMARY ─────────────────────────────────────────────────
print()
print("=" * 60)
passed = sum(1 for r in results if r)
total = len(results)
print(f"  RESULTS: {passed}/{total} tests passed")
if passed == total:
    print("  ALL TESTS PASSED!")
else:
    failed = [i + 1 for i, r in enumerate(results) if not r]
    print(f"  FAILED test indices: {failed}")
    sys.exit(1)
print("=" * 60)
