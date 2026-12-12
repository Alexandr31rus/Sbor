from django.http import HttpResponse
from django.shortcuts import render

from .services import page_title, welcome_text


def index(request):
    name = ""
    html = (
        f"<h1>Сбор</h1><p>{welcome_text(name)}</p>"
        "<p><a href='/about/'>О проекте</a></p>"
    )
    return HttpResponse(html)


def about(request):
    return render(request, "events/about.html", {"title": page_title("О проекте")})
