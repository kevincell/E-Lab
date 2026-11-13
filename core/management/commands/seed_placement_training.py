from core.question_banks import QuestionBankCommand


class Command(QuestionBankCommand):
    help = "Safely refresh placement-training modules, questions and tests without deleting student or faculty work."
    bank_category = "placement_training"
    bank_filename = "placement_training_questions.json"
