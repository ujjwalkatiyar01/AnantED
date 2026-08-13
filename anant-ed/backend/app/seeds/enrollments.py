"""Enrollments are created inside seed_all (app/seeds/students.py) in the same
transaction as the users, so a half-seeded class can never exist."""

from app.seeds.students import seed_all  # noqa: F401  (re-export)
