#!/usr/bin/env python3
"""Idempotent seed of patients, clinicians, and medications."""

from app.db import SessionLocal
from app.seed_data import seed_reference_data


def main() -> None:
    db = SessionLocal()
    try:
        seed_reference_data(db)
        print("Seed data applied.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
