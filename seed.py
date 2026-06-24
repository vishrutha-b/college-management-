"""
Seed script — populates MongoDB with sample students and test staff users.

Run with:
    python seed.py

Test credentials after seeding:
    Maths Professor : prof.sharma@college.edu  / Prof@1234
    Social Professor: prof.kumar@college.edu   / Prof@1234
    HOD             : hod.rao@college.edu      / Hod@12345
    Principal       : principal@college.edu    / Principal@1
"""

import asyncio

from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie

from app.core.config import settings
from app.core.security import hash_password
from app.models.student import Student
from app.models.user import User, Role
from app.models.token import RefreshToken
from app.models.exception import AccessException


STUDENTS = [
    {
        "student_id": 1,
        "name": "Raju",
        "gender": "M",
        "blood_group": "A+",
        "course": "MPC",
        "result": "Pass",
        "bank_account": "4343",
        "bank_name": "HDFC",
        "bank_branch": "HYD",
        "subjects": ["maths", "physics", "chemistry"],
        "marks_obtained": 410,
        "marks_total": 450,
        "fee": 30000,
        "discount_percent": 15.0,
        "year": 2024,
    },
    {
        "student_id": 2,
        "name": "Ravi",
        "gender": "M",
        "blood_group": "B+",
        "course": "MPC",
        "result": "Pass",
        "bank_account": "4345",
        "bank_name": "HDFC",
        "bank_branch": "HYD",
        "subjects": ["maths", "physics", "chemistry"],
        "marks_obtained": 350,
        "marks_total": 450,
        "fee": 30000,
        "discount_percent": 0.0,
        "year": 2024,
    },
    {
        "student_id": 3,
        "name": "Rani",
        "gender": "F",
        "blood_group": "O+",
        "course": "MPC",
        "result": "Fail",
        "bank_account": "4346",
        "bank_name": "HDFC",
        "bank_branch": "HYD",
        "subjects": ["maths", "physics", "chemistry"],
        "marks_obtained": 150,
        "marks_total": 450,
        "fee": 30000,
        "discount_percent": 45.0,
        "year": 2024,
    },
    {
        "student_id": 4,
        "name": "Ram",
        "gender": "M",
        "blood_group": "A+",
        "course": "BiPC",
        "result": "Pass",
        "bank_account": "4347",
        "bank_name": "HDFC",
        "bank_branch": "HYD",
        "subjects": ["biology", "physics", "chemistry"],
        "marks_obtained": 321,
        "marks_total": 450,
        "fee": 50000,
        "discount_percent": 7.0,
        "year": 2024,
    },
    {
        "student_id": 5,
        "name": "Priya",
        "gender": "F",
        "blood_group": "B-",
        "course": "CEC",
        "result": "Pass",
        "bank_account": "4348",
        "bank_name": "SBI",
        "bank_branch": "HYD",
        "subjects": ["commerce", "economics", "civics"],
        "marks_obtained": 390,
        "marks_total": 450,
        "fee": 25000,
        "discount_percent": 10.0,
        "year": 2024,
    },
]

USERS = [
    {
        "name": "Dr. Sharma",
        "email": "prof.sharma@college.edu",
        "password": "Prof@1234",
        "role": Role.professor,
        "subjects": ["maths", "physics"],
    },
    {
        "name": "Mr. Kumar",
        "email": "prof.kumar@college.edu",
        "password": "Prof@1234",
        "role": Role.professor,
        "subjects": ["social", "history"],   # ← teaches Social only, not Maths
    },
    {
        "name": "Dr. Rao",
        "email": "hod.rao@college.edu",
        "password": "Hod@12345",
        "role": Role.hod,
        "subjects": [],
    },
    {
        "name": "Ms. Lakshmi",
        "email": "principal@college.edu",
        "password": "Principal@1",
        "role": Role.principal,
        "subjects": [],
    },
    {
        "name": "Prof. Reddy",
        "email": "dean@college.edu",
        "password": "Dean@1234",
        "role": Role.dean,
        "subjects": [],
    },
]


async def seed():
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    await init_beanie(
        database=client[settings.DATABASE_NAME],
        document_models=[User, Student, RefreshToken, AccessException],
    )

    # Clear existing data
    await Student.delete_all()
    await User.delete_all()
    await RefreshToken.delete_all()
    await AccessException.delete_all()
    print("[OK] Cleared existing collections")

    # Insert students
    for s in STUDENTS:
        await Student(**s).insert()
    print(f"[OK] Inserted {len(STUDENTS)} students")

    # Insert users
    for u in USERS:
        await User(
            name=u["name"],
            email=u["email"],
            hashed_password=hash_password(u["password"]),
            role=u["role"],
            subjects=u.get("subjects", []),
        ).insert()
    print(f"[OK] Inserted {len(USERS)} staff users")

    client.close()
    print("\nSeeding complete!")
    print("\nTest Credentials:")
    print("  Maths Professor : prof.sharma@college.edu  / Prof@1234")
    print("  Social Professor: prof.kumar@college.edu   / Prof@1234")
    print("  HOD             : hod.rao@college.edu      / Hod@12345")
    print("  Principal       : principal@college.edu    / Principal@1")
    print("  Dean            : dean@college.edu         / Dean@1234")


if __name__ == "__main__":
    asyncio.run(seed())
