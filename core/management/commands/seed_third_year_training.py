from core.question_banks import QuestionBankCommand


class Command(QuestionBankCommand):
    help = "Safely import or refresh the third-year CS/IT course, including recognised legacy imports."
    bank_category = "third_year_training"
    bank_filename = "third_year_training_questions.json"
