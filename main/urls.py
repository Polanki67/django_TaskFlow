from django.urls import path
from django.contrib.auth import views as auth_views

from .views import (
    TaskCreateView,
    TaskDeleteView,
    TaskDetailView,
    TaskListView,
    TaskUpdateView,
    quiz_list,
    quiz_create,
    quiz_delete,
    quiz_update,
    register,
    take_quiz,
)

urlpatterns = [
    path('accounts/login/', auth_views.LoginView.as_view(
        template_name='registration/login.html',
        redirect_authenticated_user=True,
    ), name='login'),
    path('accounts/logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('accounts/register/', register, name='register'),
    path('', TaskListView.as_view(), name='task-list'),
    path('tasks/add/', TaskCreateView.as_view(), name='task-create'),
    path('tasks/<int:pk>/', TaskDetailView.as_view(), name='task-detail'),
    path('tasks/<int:pk>/edit/', TaskUpdateView.as_view(), name='task-update'),
    path('tasks/<int:pk>/delete/', TaskDeleteView.as_view(), name='task-delete'),
    path('quizzes/', quiz_list, name='quiz-list'),
    path('quizzes/create/', quiz_create, name='quiz-create'),
    path('quizzes/<int:pk>/edit/', quiz_update, name='quiz-update'),
    path('quizzes/<int:pk>/delete/', quiz_delete, name='quiz-delete'),
    path('quizzes/<int:pk>/', take_quiz, name='quiz-take'),
]
