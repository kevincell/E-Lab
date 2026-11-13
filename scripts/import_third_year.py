#!/usr/bin/env python
"""Compatibility wrapper; prefer `python manage.py seed_third_year_training`."""
import os
import sys
from pathlib import Path


def import_third_year_questions():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    import django
    django.setup()
    from django.core.management import call_command
    call_command("seed_third_year_training")


if __name__ == "__main__":
    import_third_year_questions()
