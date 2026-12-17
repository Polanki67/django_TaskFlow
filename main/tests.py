from django.test import TestCase
from django.urls import reverse

from .models import Quiz, QuizAnswer, QuizAttempt, QuizQuestion, Task


class AuthenticationViewTests(TestCase):
    def test_dashboard_redirects_to_login_for_signed_out_users(self):
        response = self.client.get(reverse('task-list'))

        self.assertRedirects(
            response,
            '{}?next={}'.format(reverse('login'), reverse('task-list')),
        )

    def test_registration_creates_account_and_logs_user_in(self):
        response = self.client.post(
            reverse('register'),
            {
                'username': 'newuser',
                'password1': 'Safe-password-781!',
                'password2': 'Safe-password-781!',
            },
        )

        self.assertRedirects(response, reverse('task-list'))
        self.assertTrue(response.wsgi_request.user.is_authenticated)


class TaskAdminDateFilterTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model

        self.admin_user = get_user_model().objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='test-password',
        )
        self.client.force_login(self.admin_user)

    def test_exact_due_date_filter_shows_only_matching_tasks(self):
        Task.objects.create(title='Due on selected date', due_date='2026-12-26')
        Task.objects.create(title='Due on another date', due_date='2026-12-27')

        response = self.client.get(
            reverse('admin:main_task_changelist'),
            {'due_date_exact': '2026-12-26'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Due on selected date')
        self.assertNotContains(response, 'Due on another date')
        self.assertContains(response, 'type="date"')


class TaskViewTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model

        self.user = get_user_model().objects.create_user(
            username='task-owner',
            password='test-password',
        )
        self.client.force_login(self.user)

    def test_task_list_displays_tasks(self):
        task = Task.objects.create(title='Prepare report', owner=self.user)

        response = self.client.get(reverse('task-list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, task.title)

    def test_task_list_shows_clear_edit_and_delete_actions(self):
        task = Task.objects.create(
            title='Prepare report',
            category='School',
            priority=Task.Priority.HIGH,
            owner=self.user,
        )

        response = self.client.get(reverse('task-list'))

        self.assertContains(response, 'School')
        self.assertContains(response, 'High priority')
        self.assertContains(response, reverse('task-update', args=[task.pk]))
        self.assertContains(response, reverse('task-delete', args=[task.pk]))
        self.assertContains(response, '> Edit</a>')
        self.assertContains(response, '> Delete</a>')

    def test_task_list_hides_tasks_owned_by_another_user(self):
        from django.contrib.auth import get_user_model

        another_user = get_user_model().objects.create_user(
            username='another-user',
            password='test-password',
        )
        Task.objects.create(title='Private task', owner=another_user)

        response = self.client.get(reverse('task-list'))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Private task')

    def test_create_task_saves_valid_post(self):
        response = self.client.post(
            reverse('task-create'),
            {
                'title': 'Prepare report',
                'category': 'Planning',
                'priority': Task.Priority.HIGH,
                'description': 'Summarize this week.',
                'status': Task.Status.TODO,
                'due_date': '',
            },
        )

        self.assertRedirects(response, reverse('task-list'))
        self.assertTrue(
            Task.objects.filter(
                title='Prepare report',
                owner=self.user,
                category='Planning',
                priority=Task.Priority.HIGH,
            ).exists()
        )

    def test_update_task_saves_category_priority_and_status(self):
        task = Task.objects.create(title='Prepare report', owner=self.user)

        response = self.client.post(
            reverse('task-update', args=[task.pk]),
            {
                'title': 'Prepare final report',
                'category': 'School',
                'priority': Task.Priority.HIGH,
                'description': 'Include the latest results.',
                'status': Task.Status.IN_PROGRESS,
                'due_date': '2026-12-27',
            },
        )

        self.assertRedirects(response, reverse('task-list'))
        task.refresh_from_db()
        self.assertEqual(task.title, 'Prepare final report')
        self.assertEqual(task.category, 'School')
        self.assertEqual(task.priority, Task.Priority.HIGH)
        self.assertEqual(task.status, Task.Status.IN_PROGRESS)
        self.assertEqual(task.due_date.isoformat(), '2026-12-27')

    def test_delete_requires_post(self):
        task = Task.objects.create(title='Prepare report', owner=self.user)

        response = self.client.get(reverse('task-delete', args=[task.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertTrue(Task.objects.filter(pk=task.pk).exists())

    def test_delete_removes_an_owned_task_on_post(self):
        task = Task.objects.create(title='Prepare report', owner=self.user)

        response = self.client.post(reverse('task-delete', args=[task.pk]))

        self.assertRedirects(response, reverse('task-list'))
        self.assertFalse(Task.objects.filter(pk=task.pk).exists())

    def test_user_cannot_open_another_users_task(self):
        from django.contrib.auth import get_user_model

        another_user = get_user_model().objects.create_user(
            username='another-user',
            password='test-password',
        )
        task = Task.objects.create(title='Private task', owner=another_user)

        response = self.client.get(reverse('task-detail', args=[task.pk]))

        self.assertEqual(response.status_code, 404)


class QuizViewTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model

        self.user = get_user_model().objects.create_user(
            username='quiz-taker',
            password='test-password',
        )
        self.client.force_login(self.user)
        self.quiz = Quiz.objects.create(
            title='Science quiz',
            description='Answer these questions.',
            is_published=True,
        )
        self.question = QuizQuestion.objects.create(
            quiz=self.quiz,
            text='What is the boiling point of water?',
        )

    def test_quiz_list_only_shows_published_quizzes(self):
        Quiz.objects.create(title='Draft quiz')

        response = self.client.get(reverse('quiz-list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.quiz.title)
        self.assertNotContains(response, 'Draft quiz')

    def test_submitting_written_answers_saves_attempt_and_response(self):
        response = self.client.post(
            reverse('quiz-take', args=[self.quiz.pk]),
            {
                'participant_name': 'Alex',
                'question_{}'.format(self.question.pk): '100 degrees Celsius',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'saved for review')
        attempt = QuizAttempt.objects.get(quiz=self.quiz)
        answer = QuizAnswer.objects.get(attempt=attempt)
        self.assertEqual(attempt.participant_name, 'Alex')
        self.assertEqual(attempt.participant, self.user)
        self.assertEqual(attempt.review_status, QuizAttempt.ReviewStatus.PENDING)
        self.assertEqual(answer.response, '100 degrees Celsius')
        self.assertEqual(answer.question_text, self.question.text)

    def test_incomplete_submission_does_not_save_attempt(self):
        response = self.client.post(
            reverse('quiz-take', args=[self.quiz.pk]),
            {'participant_name': 'Alex'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(QuizAttempt.objects.count(), 0)

    def test_quizzes_require_login(self):
        self.client.logout()

        response = self.client.get(reverse('quiz-list'))

        self.assertRedirects(
            response,
            '{}?next={}'.format(reverse('login'), reverse('quiz-list')),
        )


class QuizManagementTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model

        self.user = get_user_model().objects.create_user(
            username='quiz-creator',
            password='test-password',
        )
        self.client.force_login(self.user)

    def test_quiz_page_has_separate_create_attempt_and_my_quiz_links(self):
        response = self.client.get(reverse('quiz-list'))

        self.assertContains(response, 'My quizzes')
        self.assertContains(response, 'Attempt quiz')
        self.assertContains(response, 'Create quiz')
        self.assertContains(response, reverse('quiz-list') + '#my-quizzes')
        self.assertContains(response, reverse('quiz-list') + '#available-quizzes')
        self.assertContains(response, reverse('quiz-create'))

    def quiz_form_data(self, title='Cell biology review'):
        return {
            'title': title,
            'description': 'A short biology quiz.',
            'questions-TOTAL_FORMS': '1',
            'questions-INITIAL_FORMS': '0',
            'questions-MIN_NUM_FORMS': '1',
            'questions-MAX_NUM_FORMS': '1000',
            'questions-0-text': 'What is the basic unit of life?',
            'questions-0-order': '0',
        }

    def test_quiz_builder_starts_with_one_question(self):
        response = self.client.get(reverse('quiz-create'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['question_formset'].forms), 1)

    def test_create_quiz_publishes_it_and_opens_attempt_page(self):
        data = self.quiz_form_data()
        data.update(
            {
                'questions-TOTAL_FORMS': '2',
                'questions-1-text': 'What organelle contains DNA?',
                'questions-1-order': '1',
            }
        )
        response = self.client.post(
            reverse('quiz-create'),
            data,
        )

        quiz = Quiz.objects.get(title='Cell biology review')
        self.assertRedirects(
            response,
            reverse('quiz-take', args=[quiz.pk]),
        )
        self.assertEqual(quiz.owner, self.user)
        self.assertTrue(quiz.is_published)
        self.assertEqual(quiz.questions.count(), 2)

        attempt_response = self.client.get(reverse('quiz-take', args=[quiz.pk]))
        self.assertContains(attempt_response, 'What is the basic unit of life?')
        self.assertContains(attempt_response, 'What organelle contains DNA?')

    def test_quiz_requires_at_least_one_question(self):
        data = self.quiz_form_data()
        data['questions-TOTAL_FORMS'] = '0'
        data.pop('questions-0-text')
        data.pop('questions-0-order')

        response = self.client.post(reverse('quiz-create'), data)

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Quiz.objects.filter(title='Cell biology review').exists())
        self.assertContains(response, 'at least 1')

    def test_owner_can_edit_quiz_and_its_question(self):
        quiz = Quiz.objects.create(
            owner=self.user,
            title='First title',
            is_published=True,
        )
        question = QuizQuestion.objects.create(
            quiz=quiz,
            text='Old question?',
        )
        data = {
            'title': 'Updated quiz title',
            'description': 'Updated description.',
            'questions-TOTAL_FORMS': '1',
            'questions-INITIAL_FORMS': '1',
            'questions-MIN_NUM_FORMS': '1',
            'questions-MAX_NUM_FORMS': '1000',
            'questions-0-id': str(question.pk),
            'questions-0-text': 'Updated question?',
            'questions-0-order': '0',
        }

        response = self.client.post(
            reverse('quiz-update', args=[quiz.pk]),
            data,
        )

        self.assertRedirects(response, reverse('quiz-take', args=[quiz.pk]))
        quiz.refresh_from_db()
        question.refresh_from_db()
        self.assertEqual(quiz.title, 'Updated quiz title')
        self.assertEqual(question.text, 'Updated question?')

    def test_user_cannot_edit_or_delete_another_users_quiz(self):
        from django.contrib.auth import get_user_model

        other_user = get_user_model().objects.create_user(
            username='another-quiz-creator',
            password='test-password',
        )
        quiz = Quiz.objects.create(
            owner=other_user,
            title='Private quiz',
            is_published=True,
        )
        question = QuizQuestion.objects.create(
            quiz=quiz,
            text='Private question?',
        )

        self.assertEqual(
            self.client.get(reverse('quiz-update', args=[quiz.pk])).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(reverse('quiz-delete', args=[quiz.pk])).status_code,
            404,
        )
        self.assertTrue(Quiz.objects.filter(pk=quiz.pk).exists())
        self.assertTrue(QuizQuestion.objects.filter(pk=question.pk).exists())

    def test_owner_can_delete_quiz_and_its_attempts(self):
        quiz = Quiz.objects.create(
            owner=self.user,
            title='Quiz to remove',
            is_published=True,
        )
        attempt = QuizAttempt.objects.create(
            quiz=quiz,
            participant=self.user,
            participant_name='Quiz creator',
        )
        QuizAnswer.objects.create(
            attempt=attempt,
            question_text='Question?',
            response='Answer',
        )

        response = self.client.post(reverse('quiz-delete', args=[quiz.pk]))

        self.assertRedirects(response, reverse('quiz-list'))
        self.assertFalse(Quiz.objects.filter(pk=quiz.pk).exists())
        self.assertFalse(QuizAttempt.objects.filter(pk=attempt.pk).exists())
        self.assertFalse(QuizAnswer.objects.filter(attempt=attempt).exists())
