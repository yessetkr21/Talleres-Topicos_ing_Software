from django.contrib import admin
from django.urls import path, include
from django.http import HttpResponse
import os

def index(request):
    html_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'templates', 'frontend_simple.html')
    with open(html_path, 'r', encoding='utf-8') as f:
        return HttpResponse(f.read(), content_type='text/html')

urlpatterns = [
    path('', index, name='index'),
    path('admin/', admin.site.urls),
    path('api/', include('motos_yamaha.urls')),
]
