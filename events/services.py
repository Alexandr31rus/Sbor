def welcome_text(name: str) -> str:
    """Приветствие для главной сраницы."""
    name = name.strip().capitalize()
    if not name:
        name = "Гость"
    return f"Привет, {name}! Добро пожаловать в <<Сбор>>."


def page_title(title: str, site: str = "Сбор") -> str:
    """Заголовок страницы: «О проекте — Сбор»."""
    title = " ".join(title.split())
    if not title:
        return site
    return f"{title} - {site}"
