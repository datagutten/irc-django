from django.urls import path, include
from web import views

app_name = 'web'

urlpatterns = [
    path('', views.show_networks, name='index'),
    path('networks', views.show_networks, name='networks'),
    path('network/<str:network>', views.show_network, name='network'),
    path('messages/<int:channel>', views.show_messages, name='channel'),
]
