# silvia/urls.py
from django.contrib import admin
from django.urls import path
from core import views as core_views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', core_views.chat_page, name='chat_page'),
    path('api/ingest/', core_views.ingest_view, name='ingest_view'),
    path('api/ask/', core_views.ask_view, name='ask_view'),  # <- frontend chama este
]

# servir estáticos em DEBUG
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.BASE_DIR / 'silvia' / 'static')
