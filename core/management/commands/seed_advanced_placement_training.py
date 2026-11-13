from core.question_banks import QuestionBankCommand


class Command(QuestionBankCommand):
    help = "Safely refresh advanced placement-training modules, questions and tests without deleting work."
    bank_category = "advanced_placement_training"
    bank_filename = "advanced_placement_training_questions.json"
