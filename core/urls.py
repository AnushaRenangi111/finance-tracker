from django.urls import path
from django.contrib.auth.views import LoginView, LogoutView
from . import views

urlpatterns = [
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(template_name='core/login.html', next_page='/dashboard/'), name='login'),
    path('logout/', LogoutView.as_view(next_page='/login/'), name='logout'),
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),
    path('calendar/', views.CalendarView.as_view(), name='calendar'),
    path('entries/popup/<str:date_str>/', views.DayPopupView.as_view(), name='day_popup'),
    path('entries/add-form/', views.GetAddFormView.as_view(), name='add_form'),
    path('entries/add/', views.AddEntryView.as_view(), name='add_entry'),
    path('entries/edit/<int:entry_id>/', views.EditEntryView.as_view(), name='edit_entry'),
    path('entries/delete/<int:entry_id>/', views.DeleteEntryView.as_view(), name='delete_entry'),
    path('entries/row/<int:entry_id>/', views.GetEntryRowView.as_view(), name='entry_row'),
]
