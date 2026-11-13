from django.db import migrations, models
from django.db.models import Q


def merge_flat_assignments(apps, schema_editor):
    """Merge derived slots without deleting questions, submissions or unlocks."""
    Module = apps.get_model("core", "Module")
    Assignment = apps.get_model("core", "ModuleQuestionAssignment")
    Slot = apps.get_model("core", "AssignedQuestion")
    db = schema_editor.connection.alias
    flat = Module.objects.using(db).filter(
        Q(category__in=["placement_training", "advanced_placement_training"]) | Q(category__icontains="dbms"))
    pairs = Assignment.objects.using(db).filter(module__in=flat).order_by().values_list("student_id", "module_id").distinct()
    for student_id, module_id in pairs.iterator():
        assignments = list(Assignment.objects.using(db).filter(student_id=student_id, module_id=module_id).order_by("created_at", "pk"))
        keeper = next((a for a in assignments if a.difficulty == "all"), assignments[0])
        kept = {s.question_id: s for s in Slot.objects.using(db).filter(assignment=keeper)}
        order = max((s.order for s in kept.values()), default=0)
        others = [a.pk for a in assignments if a.pk != keeper.pk]
        for slot in Slot.objects.using(db).filter(assignment_id__in=others).order_by("assignment__created_at", "order", "pk"):
            if slot.question_id in kept:
                existing = kept[slot.question_id]
                for field in ("unlocked_at", "completed_at"):
                    dates = [d for d in (getattr(existing, field), getattr(slot, field)) if d]
                    setattr(existing, field, min(dates) if dates else None)
                existing.save(using=db, update_fields=["unlocked_at", "completed_at"])
            else:
                order += 1
                slot.assignment_id, slot.order = keeper.pk, order
                slot.save(using=db, update_fields=["assignment", "order"])
                kept[slot.question_id] = slot
        Assignment.objects.using(db).filter(pk__in=others).delete()
        Assignment.objects.using(db).filter(pk=keeper.pk).update(difficulty="all", completed_at=None)


class Migration(migrations.Migration):
    dependencies = [("core", "0032_hint_context_identity")]
    operations = [
        migrations.AlterField(
            model_name="modulequestionassignment", name="difficulty",
            field=models.CharField(max_length=16, default="easy",
                                   choices=[("easy", "Easy"), ("medium", "Medium"), ("hard", "Hard"), ("all", "All questions")]),
        ),
        migrations.RunPython(merge_flat_assignments, migrations.RunPython.noop),
    ]
