
from django.urls import path
from . import views


urlpatterns = [
    path('', views.home, name='home'),

    path('register/', views.register, name='register'),
    path('verify-otp/', views.verify_otp, name='verify_otp'),

    path('login/', views.login_view, name='login'),
    path('forgot-password/', views.forgot_password, name='forgot_password'),
    path('verify-reset-otp/', views.verify_reset_otp, name='verify_reset_otp'),
    path('reset-password/', views.reset_password, name='reset_password'),

    path('dashboard/', views.dashboard, name='dashboard'),

    path('add-transaction/', views.add_transaction, name='add_transaction'),
    path(
        'edit-transaction/<int:transaction_id>/',
        views.edit_transaction,
        name='edit_transaction'
    ),
    path(
        'delete-transaction/<int:transaction_id>/',
        views.delete_transaction,
        name='delete_transaction'
    ),

    path('add-budget/', views.add_budget, name='add_budget'),
    path(
        'delete-budget/<int:budget_id>/',
        views.delete_budget,
        name='delete_budget'
    ),

    path('add-savings-goal/', views.add_savings_goal, name='add_savings_goal'),
    path(
        'update-savings-goal/<int:goal_id>/',
        views.update_savings_goal,
        name='update_savings_goal'
    ),
    path(
        'delete-savings-goal/<int:goal_id>/',
        views.delete_savings_goal,
        name='delete_savings_goal'
    ),

    path('logout/', views.logout_view, name='logout'),
]
