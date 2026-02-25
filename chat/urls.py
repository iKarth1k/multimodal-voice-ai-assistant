from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('api/send-text/', views.send_text, name='send_text'),
    path('api/send-voice/', views.send_voice, name='send_voice'),
]
