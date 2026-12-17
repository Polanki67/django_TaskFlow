from django import forms
from django.forms import inlineformset_factory

from .models import Quiz, QuizQuestion, Task


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = (
            'title',
            'category',
            'priority',
            'description',
            'status',
            'due_date',
        )
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'e.g. Finish biology notes'}),
            'category': forms.TextInput(attrs={'placeholder': 'e.g. School, Work, Personal'}),
            'description': forms.Textarea(
                attrs={'rows': 4, 'placeholder': 'Add details or next steps...'}
            ),
            'due_date': forms.DateInput(attrs={'type': 'date'}),
        }


class QuizForm(forms.ModelForm):
    class Meta:
        model = Quiz
        fields = ('title', 'description')
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'e.g. Biology revision'}),
            'description': forms.Textarea(
                attrs={'rows': 3, 'placeholder': 'What will this quiz cover?'}
            ),
        }


class QuizQuestionForm(forms.ModelForm):
    class Meta:
        model = QuizQuestion
        fields = ('text', 'order')
        labels = {'text': 'Question'}
        widgets = {
            'text': forms.Textarea(
                attrs={'rows': 3, 'placeholder': 'Write a question for participants...'}
            ),
            'order': forms.HiddenInput(),
        }


QuizQuestionFormSet = inlineformset_factory(
    Quiz,
    QuizQuestion,
    form=QuizQuestionForm,
    extra=0,
    min_num=1,
    validate_min=True,
    can_delete=True,
)


class QuizSubmissionForm(forms.Form):
    participant_name = forms.CharField(
        max_length=100,
        required=False,
        label='Your name (optional)',
    )

    def __init__(self, *args, questions, **kwargs):
        super().__init__(*args, **kwargs)
        for question in questions:
            self.fields['question_{}'.format(question.pk)] = forms.CharField(
                label=question.text,
                widget=forms.Textarea(attrs={'rows': 3}),
                strip=True,
            )
