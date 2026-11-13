from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("core", "0031_user_branch_choices")]

    operations = [
        migrations.AddField(
            model_name="studentquestionhint", name="context_key",
            field=models.CharField(blank=True, default="", max_length=255),
        ),
        migrations.AlterField(
            model_name="studentquestionhint", name="language",
            field=models.CharField(blank=True, default="", max_length=16,
                                   help_text="Language the hint was written for (c, cpp, python, java, sql)."),
        ),
        migrations.AddField(
            model_name="generatedhintset", name="question_fingerprint",
            field=models.CharField(blank=True, default="", max_length=64),
        ),
        migrations.RemoveConstraint(model_name="generatedhintset", name="uniq_hint_set"),
        migrations.AddConstraint(
            model_name="generatedhintset",
            constraint=models.UniqueConstraint(
                fields=["question", "language", "difficulty", "code_hash", "prompt_version", "model_name", "question_fingerprint"],
                name="uniq_hint_set",
            ),
        ),
    ]
