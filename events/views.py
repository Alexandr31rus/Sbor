from django.http import Http404, HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.html import escape

from .data import EVENTS
from .services import build_querystring, get_int_param, page_title


def _list_url(params, **changes):
    """Строит URL списка событий с изменёнными параметрами запроса.

    Внутренний помощник: берёт адрес маршрута `events:list` и дописывает к нему
    строку запроса, собранную из `params` с учётом `changes`. Используется для
    ссылок-фильтров по городам, чтобы при смене города сохранялись остальные
    параметры адреса (например, `limit`).

    Args:
        params: Текущие параметры запроса (обычно `request.GET.dict()`).
        **changes: Изменения параметров; значение `None` удаляет ключ.

    Returns:
        Относительный URL вида «/events/?city=Казань» или «/events/», если
        параметров не осталось.
    """
    return reverse("events:list") + build_querystring(params, **changes)


def event_list(request):
    """Список событий с фильтром по городу и ограничением количества.

    Читает из GET-параметров:
        - `city` — фильтр по городу (регистронезависимый); пустое значение
          или отсутствие параметра означает «все города»;
        - `limit` — сколько событий показать; разбирается через
          `get_int_param` (мусор → значение по умолчанию, меньше 1 → 1).

    Возвращает HTML-страницу со списком событий, ссылками-фильтрами по городам
    (сохраняющими остальные параметры запроса) и ссылкой «все» для сброса
    фильтра. Все подставляемые в HTML значения экранируются через `escape`.

    Args:
        request: HTTP-запрос Django; параметры читаются из `request.GET`.

    Returns:
        `HttpResponse` с HTML-разметкой страницы списка.
    """
    city = request.GET.get("city", "").strip()
    limit = get_int_param(request.GET, "limit", default=len(EVENTS))

    events = EVENTS
    if city:
        events = [e for e in events if e["city"].lower() == city.lower()]
    events = events[:limit]

    cities = sorted({e["city"] for e in EVENTS if e["city"]})
    params = request.GET.dict()
    links = " | ".join(
        f'<a href="{escape(_list_url(params, city=c))}">{escape(c)}</a>' for c in cities
    )
    items = ""
    for event in events:
        url = reverse("events:detail", kwargs={"slug": event["slug"]})
        items += f'<li><a href="{url}">{escape(event["title"])}</a>, {escape(event["starts_at"])}</li>'
    heading = f"События: {escape(city)}" if city else "Все события"
    return HttpResponse(
        f'<h1>{heading}</h1><p>Города: {links} | <a href="{reverse("events:list")}">все</a></p><ul>{items}</ul>'
    )


def event_detail(request, slug):
    """Страница отдельного события по его слагу.

    Слаг нормализуется к нижнему регистру: если в адресе пришёл слаг с
    заглавными буквами, выполняется постоянный (301) редирект на канонический
    URL в нижнем регистре. Если событие с таким слагом не найдено — `Http404`.

    Для онлайн-событий вместо города в карточке выводится «онлайн». Все
    подставляемые в HTML значения экранируются через `escape`.

    Args:
        request: HTTP-запрос Django.
        slug: Слаг события из URL; регистр может быть любым.

    Returns:
        `HttpResponse` с карточкой события или `HttpResponsePermanentRedirect`
        на URL с каноническим (нижним) регистром слага.

    Raises:
        Http404: Если события с указанным слагом нет в `EVENTS`.

    Examples:
        URL «/events/Python-Meetup/» → 301 на «/events/python-meetup/».
    """
    if slug != slug.lower():
        return redirect("events:detail", slug=slug.lower(), permanent=True)
    event = next((e for e in EVENTS if e["slug"] == slug), None)
    if event is None:
        raise Http404("Событие не найдено")
    where = "онлайн" if event["is_online"] else event["city"]
    return HttpResponse(
        f"<h1>{escape(event['title'])}</h1>"
        f"<p>{escape(event['starts_at'])}, {escape(where)}</p>"
        f"<p>{escape(event['description'])}</p>"
    )


def about(request):
    return render(request, "events/about.html", {"title": page_title("О проекте")})
