from django.urls import path
from . import views

urlpatterns = [
    path('admin/agents/add/', views.admin_add_agent, name='admin_add_agent'),
    path('admin/agents/', views.admin_list_agents, name='admin_list_agents'),
    path('admin/agents/<int:agent_id>/edit/', views.admin_edit_agent, name='admin_edit_agent'),
    path('admin/agents/<int:agent_id>/delete/', views.admin_delete_agent, name='admin_delete_agent'),
    path('admin/tasks/', views.admin_list_tasks, name='admin_list_tasks'),
    path('admin/auto-assign/', views.trigger_auto_assign, name='trigger_auto_assign'),
    path('admin/tasks/<int:task_id>/assign/', views.admin_assign_task, name='admin_assign_task'),
    path('agent/login/', views.agent_login, name='agent_login'),
    path('agent/change-password/', views.agent_change_password, name='agent_change_password'),
    path('agent/profile/', views.agent_profile_update, name='agent_profile_update'),
    path('agent/dashboard/', views.agent_dashboard, name='agent_dashboard'),
    path('agent/task/<int:task_id>/update/', views.agent_update_status, name='agent_update_status'),
    path('agent/logout/', views.agent_logout, name='agent_logout'),
]
