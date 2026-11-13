"""Transactional refresh of bundled banks, never a destructive database reseed.

Only positively matched questions are refreshed. Unseen questions, faculty
authorship, inactive flags, submissions, assignments and hint unlocks are kept.
Ambiguous legacy identities abort the entire refresh instead of guessing.
"""
import json
import math
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Q
from django.utils.text import slugify

from .models import Course, Module, Question, TestCase, User


STARTERS = {
    "50": "#include <stdio.h>\n\nint main(void) {\n    /* Write your solution here. */\n    return 0;\n}\n",
    "54": "#include <iostream>\n\nint main() {\n    // Write your solution here.\n    return 0;\n}\n",
    "62": "import java.util.Scanner;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner scanner = new Scanner(System.in);\n        // Write your solution here.\n    }\n}\n",
    "71": "def main():\n    # Write your solution here.\n    pass\n\nif __name__ == '__main__':\n    main()\n",
    "82": "-- Write your SQL query here.\n",
}

BANK_SPECS = {
    "placement_training": {
        "slug": "technical-placement-training", "aliases": ("placement-training",),
        "name": "Technical Placement Training", "year": 2, "semester": 3,
        "description": "Eleven topic-focused modules of programming and placement practice.",
        "legacy_names": {
            3: ("Week 3: Logic Building & Workflows",), 6: ("Week 6: Language Deep Dive & STL",),
            7: ("Week 7: Structures & Recursion",), 9: ("Week 9: Intro to Data Structures",),
            10: ("Week 10: Linked Lists & Recursion",), 11: ("Week 11: Competitive Programming",),
        },
    },
    "advanced_placement_training": {
        "slug": "advanced-technical-placement-training", "aliases": (),
        "name": "Advanced Technical Placement Training", "year": 3, "semester": 5,
        "description": "Ten advanced modules covering algorithms, data structures, OOP and operating systems.",
        "legacy_names": {
            2: ("Week 2: Arrays and Strings",), 3: ("Week 3: Recursion & Backtracking",),
            4: ("Week 4: Linked Lists & Stacks",), 5: ("Week 5: Trees and BST",),
            8: ("Week 8: Sorting, Greedy & DP",), 9: ("Week 9: OOP & Design Patterns",),
            10: ("Week 10: OS Fundamentals",),
        },
    },
    "third_year_training": {
        "slug": "third-year-training", "aliases": (), "name": "Third Year CS/IT Training",
        "year": 3, "semester": 5, "legacy_names": {},
        "description": "Subject-specific practice in compilers, networks, software engineering, databases, AI and ML.",
    },
    "dbms_sql": {
        "slug": "dbms-sql", "aliases": ("database-management-systems",),
        "name": "Database Management Systems (SQL)", "year": 2, "semester": 4,
        "description": "SQL retrieval, grouping, joins and subqueries with executable SQLite fixtures.",
        "module_category": "dbms-sql", "language_id": 82,
        "legacy_names": {1: ("Module 1: Basics of SQL",)},
    },
}


def question_bank_slug(category, order, question):
    if question.get("slug"):
        return question["slug"]
    title = slugify(question["title"])
    if category == "placement_training":
        return f"{title}-w{order}"
    if category == "advanced_placement_training":
        return f"{title}-adv-w{order}"
    prefix = "dbms" if category == "dbms_sql" else "ty"
    return f"{prefix}-m{order}-{title}"


def validate_question_bank(bank, category):
    """Validate the complete payload before making the first database write."""
    if not isinstance(bank, dict) or bank.get("category") != category:
        raise CommandError(f"Expected a {category} question bank.")
    modules = bank.get("modules")
    if not isinstance(modules, list) or not modules:
        raise CommandError("The bank must contain modules.")
    orders, names = set(), set()
    for module in modules:
        if not isinstance(module, dict):
            raise CommandError("Every module must be an object.")
        order, name = module.get("module_order"), module.get("module")
        if not isinstance(order, int) or isinstance(order, bool) or not 1 <= order <= 65535:
            raise CommandError("Module orders must be positive integers.")
        if not isinstance(name, str) or not name.strip() or len(name) > 120 or order in orders or name in names:
            raise CommandError("Module names and orders must be valid and unique.")
        orders.add(order)
        names.add(name)
        if not isinstance(module.get("description", ""), str):
            raise CommandError(f"{name}: module descriptions must be text.")
        questions = module.get("questions")
        if not isinstance(questions, list) or not questions:
            raise CommandError(f"{name}: no questions supplied; refusing an empty refresh.")
        titles, slugs = set(), set()
        for question in questions:
            if not isinstance(question, dict):
                raise CommandError(f"{name}: every question must be an object.")
            title = question.get("title")
            if not isinstance(title, str) or not title.strip() or len(title) > 160 or title in titles:
                raise CommandError(f"{name}: question titles must be valid and unique.")
            slug = question_bank_slug(category, order, question)
            if not isinstance(slug, str) or not slug or len(slug) > 180 or slugify(slug) != slug or slug in slugs:
                raise CommandError(f"{name}: question slugs must be valid and unique.")
            titles.add(title)
            slugs.add(slug)
            if question.get("difficulty") not in Question.Difficulty.values:
                raise CommandError(f"{title}: invalid difficulty.")
            if not isinstance(question.get("description"), str) or not question["description"].strip():
                raise CommandError(f"{title}: a task description is required.")
            tests = question.get("test_cases")
            if not isinstance(tests, list) or not tests:
                raise CommandError(f"{title}: executable test cases are required.")
            for test in tests:
                if (not isinstance(test, dict) or not isinstance(test.get("input"), str)
                        or not isinstance(test.get("expected_output"), str) or not isinstance(test.get("is_sample"), bool)):
                    raise CommandError(f"{title}: every test needs input, expected_output and a boolean is_sample.")
            if not any(t["is_sample"] for t in tests) or not any(not t["is_sample"] for t in tests):
                raise CommandError(f"{title}: both public and hidden tests are required.")
            for flag in ("is_mandatory", "is_active", "allow_multiple_languages"):
                if flag in question and not isinstance(question[flag], bool):
                    raise CommandError(f"{title}: {flag} must be a boolean.")
            limit = question.get("time_limit", 2.0)
            memory = question.get("memory_limit_kb", 128000)
            if not isinstance(limit, (int, float)) or isinstance(limit, bool) or not math.isfinite(limit) or limit <= 0:
                raise CommandError(f"{title}: invalid time limit.")
            if not isinstance(memory, int) or isinstance(memory, bool) or not 1 <= memory <= 2147483647:
                raise CommandError(f"{title}: invalid memory limit.")
            language = question.get("language_id", BANK_SPECS[category].get("language_id", 50))
            if language not in (50, 54, 62, 71, 82):
                raise CommandError(f"{title}: unsupported language.")
            if category == "dbms_sql" and language != 82:
                raise CommandError(f"{title}: DBMS banks must use SQL (language_id 82).")
            level = question.get("csv_level", question.get("level", order))
            if not isinstance(level, int) or isinstance(level, bool) or not 1 <= level <= 65535:
                raise CommandError(f"{title}: invalid question level.")
            if not isinstance(question.get("starter_code", ""), str) or not isinstance(question.get("level_range", ""), str):
                raise CommandError(f"{title}: starters and level labels must be text.")
            if len(question.get("level_range", "")) > 32 or len(tests) > 65535:
                raise CommandError(f"{title}: level labels or test counts exceed the database limits.")
            starters = question.get("starter_codes", {})
            if not isinstance(starters, dict) or any(k not in STARTERS or not isinstance(v, str) for k, v in starters.items()):
                raise CommandError(f"{title}: invalid per-language starter code.")
        if sum(q.get("is_mandatory", False) for q in questions) != 1:
            raise CommandError(f"{name}: keep exactly one mandatory showcase question.")


def _bank_course(category, spec):
    courses = list(Course.objects.select_for_update().filter(slug__in=(spec["slug"], *spec["aliases"])))
    if len(courses) > 1:
        raise CommandError(f"Multiple legacy courses match {spec['name']}; reconcile them before importing.")
    if courses:
        course = courses[0]
        # Repair the old default semester gate, but keep faculty names, activation
        # and proctoring choices rather than resetting them on every refresh.
        Course.objects.filter(pk=course.pk).update(year=spec["year"], semester=spec["semester"],
                                                 available_from_semester=spec["semester"])
        course.refresh_from_db()
        return course
    course, _ = Course.objects.get_or_create(slug=spec["slug"], defaults={
        "name": spec["name"], "description": spec["description"], "year": spec["year"],
        "semester": spec["semester"], "available_from_semester": spec["semester"],
        "proctoring_enabled": category != "dbms_sql",
    })
    return course


def _bank_module(course, category, spec, data):
    order = data["module_order"]
    module_category = spec.get("module_category", category)
    names = (data["module"], *spec["legacy_names"].get(order, ()))
    scope = Module.objects.filter(Q(course=course) | Q(course__isnull=True))
    matches = scope.filter(category=module_category).filter(
        Q(name__in=names) | Q(order=order, questions__slug__in=[question_bank_slug(category, order, q) for q in data["questions"]])
    )
    if category == "third_year_training":
        # The old script used the default C category and no course. Adopt only
        # its exact metadata/authorship signature, not any same-named faculty module.
        legacy = scope.filter(course__isnull=True, category="c_programming", name__in=names, order=order).filter(
            Q(description=f"Third Year {data['module']} Module") | Q(questions__created_by__username="faculty_admin")
        )
        matches = matches | legacy
    ids = matches.order_by().values_list("pk", flat=True).distinct()
    # PostgreSQL cannot combine FOR UPDATE with DISTINCT or nullable joins.
    modules = list(Module.objects.select_for_update().filter(pk__in=ids).order_by("pk"))
    if len(modules) > 1:
        raise CommandError(f"Ambiguous legacy modules for {data['module']}; no work was changed.")
    defaults = {"name": data["module"], "description": data.get("description", ""), "level": order,
                "order": order, "category": module_category, "course": course}
    if modules:
        module = modules[0]
        for field, value in defaults.items():
            setattr(module, field, value)
        module.save(update_fields=list(defaults))
        return module, False
    return Module.objects.create(**defaults), True


def _bank_question(module, category, spec, data, author):
    slug = question_bank_slug(category, module.order, data)
    question = Question.objects.select_for_update().filter(module=module, slug=slug).first()
    if question and question.title != data["title"]:
        raise CommandError(f"Slug collision for {data['title']}; refusing to replace a different question.")
    if question is None:
        # Adopt old title-slugged imports without replacing a distinct task that
        # happened to reuse a numbered slug (notably the old DBMS demo).
        identity = Q(slug=slugify(data["title"])) | Q(slug="") | Q(slug__regex=rf"^{slugify(data['title'])}-[0-9]+$")
        if category == "dbms_sql":
            identity |= Q(slug__regex=rf"^dbms-m{module.order}-q[0-9]+$")
        legacy = list(Question.objects.select_for_update().filter(module=module, title=data["title"]).filter(identity))
        if len(legacy) > 1:
            raise CommandError(f"Ambiguous legacy questions for {data['title']}; no work was changed.")
        question = legacy[0] if legacy else None
    language_id = spec.get("language_id", data.get("language_id", 50))
    multiple = category != "dbms_sql" and data.get("allow_multiple_languages", True)
    sample = next(t for t in data["test_cases"] if t["is_sample"])
    defaults = {
        "slug": slug, "title": data["title"], "description": data["description"], "difficulty": data["difficulty"],
        "csv_level": data.get("csv_level", data.get("level", module.order)), "level_range": data.get("level_range", ""),
        "starter_code": data.get("starter_code", STARTERS[str(language_id)]), "language_id": language_id,
        "time_limit": data.get("time_limit", 2.0), "memory_limit_kb": data.get("memory_limit_kb", 128000),
        "allow_multiple_languages": multiple, "starter_codes": data.get("starter_codes") or ({k: v for k, v in STARTERS.items() if k != "82"} if multiple else {}),
        "is_mandatory": data.get("is_mandatory", False), "sample_input": sample["input"], "sample_output": sample["expected_output"],
    }
    created = question is None
    if created:
        question = Question.objects.create(module=module, created_by=author, is_active=data.get("is_active", True), **defaults)
    else:
        for field, value in defaults.items():
            setattr(question, field, value)
        question.save(update_fields=list(defaults))
    tests = list(question.test_cases.all())
    keep = []
    for index, data_test in enumerate(data["test_cases"]):
        values = {"stdin": data_test["input"], "expected_output": data_test["expected_output"],
                  "is_sample": data_test["is_sample"], "order": index + 1}
        if index < len(tests):
            test = tests[index]
            for field, value in values.items():
                setattr(test, field, value)
            test.save(update_fields=list(values))
        else:
            test = TestCase.objects.create(question=question, **values)
        keep.append(test.pk)
    question.test_cases.exclude(pk__in=keep).delete()  # only derived tests, inside the bank transaction
    return created


def refresh_question_bank(bank, category, dry_run=False):
    validate_question_bank(bank, category)
    spec = BANK_SPECS[category]
    stats = {"modules_created": 0, "questions_created": 0, "questions_updated": 0}
    with transaction.atomic():
        course = _bank_course(category, spec)
        # A course row serializes concurrent imports, including the first refresh.
        Course.objects.select_for_update().get(pk=course.pk)
        author = User.objects.filter(Q(is_superuser=True) | Q(role__in=[User.Role.FACULTY, User.Role.ADMIN])).order_by("-is_superuser", "pk").first()
        for module_data in bank["modules"]:
            module, created = _bank_module(course, category, spec, module_data)
            stats["modules_created"] += created
            for question in module_data["questions"]:
                created = _bank_question(module, category, spec, question, author)
                stats["questions_created" if created else "questions_updated"] += 1
        if dry_run:
            transaction.set_rollback(True)
    return stats


class QuestionBankCommand(BaseCommand):
    bank_category = ""
    bank_filename = ""

    def add_arguments(self, parser):
        parser.add_argument("--json-path", type=Path, help="An alternative canonical bank JSON file.")
        parser.add_argument("--dry-run", action="store_true", help="Validate and report changes, then roll back all writes.")

    def handle(self, *args, **options):
        path = Path(options.get("json_path") or Path(settings.BASE_DIR) / "data" / self.bank_filename)
        try:
            bank = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise CommandError(f"Cannot read question bank {path}: {exc}") from exc
        stats = refresh_question_bank(bank, self.bank_category, dry_run=options.get("dry_run", False))
        action = "Dry run (nothing saved)" if options.get("dry_run") else "Bank refreshed"
        self.stdout.write(self.style.SUCCESS(
            f"{action}: {stats['modules_created']} modules created, {stats['questions_created']} questions created, "
            f"{stats['questions_updated']} questions updated. Unmatched questions and student work were preserved."
        ))
