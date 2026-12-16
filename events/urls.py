"""URL-конфигурация приложения `events`.

Маршруты подключаются в корневом `config/urls.py` через `include()` с
пространством имён `events`. Обращение к маршрутам из кода — через
`reverse("events:<name>")`, например `reverse("events:list")` → «/events/».

Маршруты:
    list   — список событий с фильтром по городу и лимитом (`event_list`).
    about  — страница «О проекте» (`about`).
    detail — карточка события по слагу (`event_detail`); параметр `slug`
             пропускает только латиницу, цифры, `-` и `_` (см. `is_slug`).
    create — зарезервирован под создание события, пока закомментирован.
"""

from django.urls import path

from . import views

app_name = "events"

urlpatterns = [
    path("", views.event_list, name="list"),
    path("about/", views.about, name="about"),
    # path('events/new/', views.event_create, name='create'),
    path("events/<slug:slug>/", views.event_detail, name="detail"),
]
