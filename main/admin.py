from datetime import date

from django.contrib import admin
from django.contrib.admin import SimpleListFilter

from .models import Quiz, QuizAnswer, QuizAttempt, QuizQuestion, Task


class ExactDueDateFilter(SimpleListFilter):
    title = 'exact due date'
    parameter_name = 'due_date_exact'
    template = 'admin/main/exact_due_date_filter.html'

    def lookups(self, request, model_admin):
        return (('choose', 'Choose a date'),)

    def queryset(self, request, queryset):
        value = self.value()
        if not value:
            return queryset

        try:
            selected_date = date.fromisoformat(value)
        except ValueError:
            return queryset.none()

        return queryset.filter(due_date=selected_date)


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('title', 'owner', 'category', 'priority', 'status', 'due_date', 'created_at')
    list_filter = ('status', 'priority', 'category', 'due_date', 'owner', ExactDueDateFilter)
    search_fields = ('title', 'category', 'description')


class QuizQuestionInline(admin.TabularInline):
    model = QuizQuestion
    extra = 1


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ('title', 'owner', 'is_published', 'created_at')
    list_filter = ('is_published',)
    search_fields = ('title', 'description', 'owner__username')
    inlines = [QuizQuestionInline]


class QuizAnswerInline(admin.TabularInline):
    model = QuizAnswer
    extra = 0
    can_delete = False
    fields = ('question_text', 'response')
    readonly_fields = ('question_text', 'response')

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ('quiz', 'participant', 'participant_name', 'review_status', 'submitted_at')
    list_filter = ('review_status', 'quiz')
    search_fields = ('quiz__title', 'participant_name', 'answers__response')
    readonly_fields = ('quiz', 'participant', 'participant_name', 'submitted_at')
    inlines = [QuizAnswerInline]
