from typing import List

from beanie import Document


class Student(Document):
    """
    Student document stored in MongoDB `students` collection.

    Field visibility by role tier:
    ┌──────────────────────┬──────────┬──────────┐
    │ Field                │  Tier 1  │  Tier 2  │
    │ (professor/asst)     │          │(HOD etc.)│
    ├──────────────────────┼──────────┼──────────┤
    │ id, name             │    ✅    │    ✅    │
    │ subject (matched)    │    ✅    │    ✅    │
    │ result (pass/fail)   │    ✅    │    ✅    │
    │ gender, blood_group  │    ❌    │    ✅    │
    │ course               │    ❌    │    ✅    │
    │ all subjects         │    ❌    │    ✅    │
    │ marks                │    ❌    │    ✅    │
    │ fee, discount        │    ❌    │    ✅    │
    │ year                 │    ❌    │    ✅    │
    │ bank details         │    ❌    │    ❌    │  ← admin only
    └──────────────────────┴──────────┴──────────┘
    """

    student_id: int  # human-readable numeric ID (1, 2, 3 …)
    name: str
    gender: str  # "M" | "F"
    blood_group: str  # "A+", "B+", "O+", …
    course: str  # "MPC", "BiPC", "CEC", …
    result: str  # "Pass" | "Fail"

    # Bank details — stored but never exposed via normal role APIs
    bank_account: str
    bank_name: str
    bank_branch: str

    subjects: List[str]  # ["maths", "physics", "chemistry"]
    marks_obtained: int
    marks_total: int

    fee: int  # in INR
    discount_percent: float  # 0–100
    year: int

    class Settings:
        name = "students"
