from core.question_banks import QuestionBankCommand


class Command(QuestionBankCommand):
    help = "Safely refresh the DBMS SQL course with executable examples and hidden tests, preserving student work."
    bank_category = "dbms_sql"
    bank_filename = "dbms_questions.json"
