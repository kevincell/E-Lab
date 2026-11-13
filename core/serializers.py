from rest_framework import serializers

from .models import Module, Progress, Question, Submission, SubQuestion
from .services import submission_feedback


class ModuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Module
        fields = ("id", "name", "description", "level", "order")


class QuestionSerializer(serializers.ModelSerializer):
    module = ModuleSerializer(read_only=True)

    class Meta:
        model = Question
        fields = (
            "id",
            "module",
            "title",
            "description",
            "difficulty",
            "sample_input",
            "sample_output",
            "starter_code",
            "language_id",
            "time_limit",
            "memory_limit_kb",
        )


class SubmissionSerializer(serializers.ModelSerializer):
    question_title = serializers.CharField(source="question.title", read_only=True)
    subquestion = serializers.PrimaryKeyRelatedField(
        queryset=SubQuestion.objects.filter(is_active=True), required=False, allow_null=True,
    )
    subquestion_title = serializers.CharField(source="subquestion.title", read_only=True, default="")
    subquestion_type = serializers.CharField(source="subquestion.type", read_only=True, default="")
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    judge_output = serializers.SerializerMethodField()
    error_output = serializers.SerializerMethodField()

    def to_internal_value(self, data):
        part = data.get("subquestion") if isinstance(data, dict) else None
        if part is not None and (isinstance(part, bool) or not isinstance(part, (int, str))):
            raise serializers.ValidationError({"subquestion": "Choose an active part of this question."})
        return super().to_internal_value(data)

    def validate(self, attrs):
        question = attrs["question"]
        part = attrs.get("subquestion")
        if part and part.main_question_id != question.pk:
            raise serializers.ValidationError({"subquestion": "Choose an active part of this question."})
        if part is None and question.subquestions.filter(is_active=True).exists():
            raise serializers.ValidationError({"subquestion": "Select the question part you are solving."})
        return attrs

    def _feedback(self, obj):
        request = self.context.get("request")
        faculty = bool(request and request.user.is_faculty_like)
        return submission_feedback(obj, faculty=faculty)

    def get_judge_output(self, obj):
        return self._feedback(obj)[0]

    def get_error_output(self, obj):
        return self._feedback(obj)[1]

    class Meta:
        model = Submission
        fields = (
            "id",
            "question",
            "question_title",
            "subquestion",
            "subquestion_title",
            "subquestion_type",
            "code",
            "language_id",
            "status",
            "status_display",
            "score",
            "execution_time",
            "memory_used",
            "judge_output",
            "error_output",
            "submitted_at",
            "judged_at",
        )
        read_only_fields = (
            "status",
            "score",
            "execution_time",
            "memory_used",
            "judge_output",
            "error_output",
            "submitted_at",
            "judged_at",
        )


class ProgressSerializer(serializers.ModelSerializer):
    module_name = serializers.CharField(source="module.name", read_only=True)

    class Meta:
        model = Progress
        fields = ("module_name", "attempted", "completed", "percentage", "updated_at")
