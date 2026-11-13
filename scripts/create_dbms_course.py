"""Deprecated: use the upsert management command instead.

    python manage.py seed_dbms_course

This wrapper avoids the old destructive delete+recreate flow (which dropped
submissions). It seeds from data/dbms_questions.json via the command.
"""
import os
import sys

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.core.management import call_command  # noqa: E402

if __name__ == "__main__":
    print("DEPRECATED: scripts/create_dbms_course.py now delegates to 'seed_dbms_course' (upsert).")
    call_command("seed_dbms_course")
