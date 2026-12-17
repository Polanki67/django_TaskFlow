from django.db import transaction
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .forms import QuizForm, QuizQuestionFormSet, QuizSubmissionForm, TaskForm
from .models import Quiz, QuizAnswer, QuizAttempt, Task


class TaskListView(LoginRequiredMixin, ListView):
    model = Task
    template_name = 'main/task_list.html'
    context_object_name = 'tasks'

    def get_queryset(self):
        return Task.objects.filter(owner=self.request.user)


class TaskDetailView(LoginRequiredMixin, DetailView):
    model = Task
    template_name = 'main/task_detail.html'
    context_object_name = 'task'

    def get_queryset(self):
        return Task.objects.filter(owner=self.request.user)


class TaskCreateView(LoginRequiredMixin, CreateView):
    model = Task
    form_class = TaskForm
    template_name = 'main/task_form.html'
    success_url = reverse_lazy('task-list')

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class TaskUpdateView(LoginRequiredMixin, UpdateView):
    model = Task
    form_class = TaskForm
    template_name = 'main/task_form.html'
    success_url = reverse_lazy('task-list')

    def get_queryset(self):
        return Task.objects.filter(owner=self.request.user)


class TaskDeleteView(LoginRequiredMixin, DeleteView):
    model = Task
    template_name = 'main/task_confirm_delete.html'
    success_url = reverse_lazy('task-list')

    def get_queryset(self):
        return Task.objects.filter(owner=self.request.user)


def register(request):
    if request.user.is_authenticated:
        return redirect('task-list')

    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('task-list')
    else:
        form = UserCreationForm()

    return render(request, 'registration/register.html', {'form': form})


@login_required
def quiz_list(request):
    my_quizzes = Quiz.objects.filter(owner=request.user).annotate(
        question_count=Count('questions')
    )
    quizzes = Quiz.objects.filter(is_published=True).exclude(
        owner=request.user
    ).annotate(question_count=Count('questions'))
    return render(
        request,
        'main/quiz_list.html',
        {'quizzes': quizzes, 'my_quizzes': my_quizzes},
    )


def _set_question_order_initial(formset):
    for index, question_form in enumerate(formset.forms):
        if not question_form.instance.pk:
            question_form.initial.setdefault('order', index)


@login_required
def quiz_create(request):
    if request.method == 'POST':
        form = QuizForm(request.POST)
        question_formset = QuizQuestionFormSet(
            request.POST,
            prefix='questions',
        )
        if form.is_valid() and question_formset.is_valid():
            with transaction.atomic():
                quiz = form.save(commit=False)
                quiz.owner = request.user
                quiz.is_published = True
                quiz.save()
                question_formset.instance = quiz
                question_formset.save()
            return redirect('quiz-take', pk=quiz.pk)
    else:
        form = QuizForm()
        question_formset = QuizQuestionFormSet(
            instance=Quiz(),
            prefix='questions',
        )

    _set_question_order_initial(question_formset)
    return render(
        request,
        'main/quiz_form.html',
        {'form': form, 'question_formset': question_formset},
    )


@login_required
def quiz_update(request, pk):
    quiz = get_object_or_404(Quiz, pk=pk, owner=request.user)
    if request.method == 'POST':
        form = QuizForm(request.POST, instance=quiz)
        question_formset = QuizQuestionFormSet(
            request.POST,
            instance=quiz,
            prefix='questions',
        )
        if form.is_valid() and question_formset.is_valid():
            with transaction.atomic():
                quiz = form.save(commit=False)
                quiz.is_published = True
                quiz.save()
                question_formset.instance = quiz
                question_formset.save()
            return redirect('quiz-take', pk=quiz.pk)
    else:
        form = QuizForm(instance=quiz)
        question_formset = QuizQuestionFormSet(
            instance=quiz,
            prefix='questions',
        )

    _set_question_order_initial(question_formset)
    return render(
        request,
        'main/quiz_form.html',
        {'form': form, 'question_formset': question_formset, 'quiz': quiz},
    )


@login_required
def quiz_delete(request, pk):
    quiz = get_object_or_404(Quiz, pk=pk, owner=request.user)
    if request.method == 'POST':
        quiz.delete()
        return redirect('quiz-list')
    return render(request, 'main/quiz_confirm_delete.html', {'quiz': quiz})


@login_required
def take_quiz(request, pk):
    quiz = get_object_or_404(Quiz, pk=pk, is_published=True)
    questions = list(quiz.questions.all())

    if request.method == 'POST':
        form = QuizSubmissionForm(request.POST, questions=questions)
        if form.is_valid() and questions:
            with transaction.atomic():
                attempt = QuizAttempt.objects.create(
                    quiz=quiz,
                    participant=request.user,
                    participant_name=form.cleaned_data['participant_name'],
                )
                QuizAnswer.objects.bulk_create([
                    QuizAnswer(
                        attempt=attempt,
                        question=question,
                        question_text=question.text,
                        response=form.cleaned_data['question_{}'.format(question.pk)],
                    )
                    for question in questions
                ])
            return render(
                request,
                'main/quiz_submitted.html',
                {'quiz': quiz, 'attempt': attempt},
            )
    else:
        form = QuizSubmissionForm(questions=questions)

    return render(
        request,
        'main/quiz_take.html',
        {'quiz': quiz, 'questions': questions, 'form': form},
    )
