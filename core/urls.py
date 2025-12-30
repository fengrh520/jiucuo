from django.urls import path
from . import views
from . import views_user

urlpatterns = [
    # Core Features
    path('', views.index, name='index'),
    path('clear_history/', views.clear_history, name='clear_history'),
    path('document/', views.document_correction, name='document'),
    path('train/', views.train_model, name='train'),
    path('get_log/<str:model_id>/', views.get_log, name='get_log'),
    path('tensorboard/launch/', views.launch_tensorboard, name='launch_tensorboard'),
    path('admin/chart/data/', views.admin_chart_data, name='admin_chart_data'),
    
    # User System
    path('register/', views_user.register_view, name='register'),
    path('login/', views_user.login_view, name='login'),
    path('logout/', views_user.logout_view, name='logout'),
    path('profile/', views_user.profile_view, name='profile'),
    path('profile/api_key/', views_user.generate_api_key, name='generate_api_key'),
    path('profile/stats/', views_user.error_stats_api, name='error_stats'),
    
    # Settings & Dictionary
    path('settings/', views_user.settings_view, name='settings'),
    path('settings/dict/add/', views_user.add_dict_entry, name='add_dict'),
    path('settings/dict/delete/<int:entry_id>/', views_user.delete_dict_entry, name='delete_dict'),
    path('settings/cloud/update/', views_user.update_cloud_config, name='update_cloud_config'),
]
