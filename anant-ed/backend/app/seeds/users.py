"""Seed data: one teacher, twelve students with the nine personas covered.

Passwords here are DEMO credentials for a seeded local database only — they
are hashed on insert and this file must never be pointed at a real deployment.
"""

from __future__ import annotations

TEACHER = {
    "email": "teacher@ananted.in",
    "display_name": "Dr. Meera Joshi",
    "password": "anant-ed-demo-teacher",
    "preferred_language": "en",
}

CLASS_CODE = "CS201"

# (name, email, language, marks, thinking, comm, parent)
STUDENTS = [
    ("Ravi Sharma",    "ravi@ananted.in",    "hi", 42, "high", "low",  "Sunita Sharma"),
    ("Kunal Verma",    "kunal@ananted.in",   "hi", 38, "mid",  "mid",  "Rajesh Verma"),
    ("Anjali Gupta",   "anjali@ananted.in",  "hi", 81, "high", "high", "Poonam Gupta"),
    ("Farhan Ahmed",   "farhan@ananted.in",  "ar", 55, "mid",  "mid",  "Imran Ahmed"),
    ("Priya Nair",     "priya@ananted.in",   "en", 78, "mid",  "high", "Lakshmi Nair"),
    ("Sourav Das",     "sourav@ananted.in",  "bn", 47, "low",  "low",  "Ratan Das"),
    ("Meghla Chakma",  "meghla@ananted.in",  "bn", 62, "high", "mid",  "Jyoti Chakma"),
    ("Aisha Khan",     "aisha@ananted.in",   "ar", 88, "low",  "high", "Salma Khan"),
    ("Vikram Singh",   "vikram@ananted.in",  "hi", 65, "low",  "mid",  "Amar Singh"),
    ("Neha Patel",     "neha@ananted.in",    "en", 90, "mid",  "mid",  "Kiran Patel"),
    ("Rahim Sheikh",   "rahim@ananted.in",   "bn", 33, "mid",  "low",  "Abdul Sheikh"),
    ("Tanvi Kulkarni", "tanvi@ananted.in",   "en", 71, "high", "low",  "Sneha Kulkarni"),
]

STUDENT_PASSWORD = "anant-ed-demo-student"
