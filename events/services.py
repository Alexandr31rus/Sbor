import re
from urllib.parse import urlencode

_CONVERTERS: dict[str, tuple[str, type]] = {
    "int": (r"[0-9]+", int),
    "slug": (r"[-a-zA-Z0-9_]+", str),
    "str": (r"[^/]+", str),
}

_PARAM_RE = re.compile(
    r"<(?:(?P<converter>int|slug|str):)?(?P<name>[A-Za-z_][A-Za-z0-9_]*)>"
)


def welcome_text(name: str) -> str:
    """Приветствие для главной страницы.

    Имя очищается от пробелов по краям и приводится к виду «Первая заглавная,
    остальные строчные». Пустое имя (или имя из одних пробелов) заменяется
    на «Гость».

    Args:
        name: Имя пользователя; может быть пустой строкой или строкой из пробелов.

    Returns:
        Строка приветствия вида «Привет, Имя! Добро пожаловать в <<Сбор>>.».

    Examples:
        >>> welcome_text("  иван  ")
        'Привет, Иван! Добро пожаловать в <<Сбор>>.'
        >>> welcome_text("   ")
        'Привет, Гость! Добро пожаловать в <<Сбор>>.'
    """    
    name = name.strip().capitalize()
    if not name:
        name = "Гость"
    return f"Привет, {name}! Добро пожаловать в <<Сбор>>."


def page_title(title: str, site: str = "Сбор") -> str:
    """Заголовок страницы в формате «<title> - <site>».

    В `title` схлопываются повторяющиеся пробелы и обрезаются пробелы по краям.
    Если после очистки `title` пуст — возвращается только `site` (без разделителя).

    Args:
        title: Заголовок страницы; может содержать лишние пробелы или быть пустым.
        site: Название сайта, добавляемое через « - ». По умолчанию «Сбор».

    Returns:
        Заголовок вида «О проекте - Сбор» или просто «Сбор», если `title` пуст.

    Examples:
        >>> page_title("  О   проекте  ")
        'О проекте - Сбор'
        >>> page_title("", site="Сбор")
        'Сбор'
    """    
    title = " ".join(title.split())
    if not title:
        return site
    return f"{title} - {site}"


def is_slug(value: str) -> bool:
    """Подходит ли строка под конвертер slug: латиница, цифры, - и _, не пусто.
    
    Допустимы только ASCII-латиница (оба регистра), цифры, дефис и подчёркивание;
    строка должна быть непустой и состоять из этих символов целиком. Кириллица,
    пробелы, точки и прочие символы не допускаются.

    Args:
        value: Проверяемая строка.

    Returns:
        True, если строка соответствует `[-a-zA-Z0-9_]+`, иначе False.

    Examples:
        >>> is_slug("python-meetup")
        True
        >>> is_slug("привет")
        False
        >>> is_slug("")
        False
    """
    pattern = r"^[A-Za-z0-9_-]+$"
    result = re.fullmatch(pattern, value)
    return bool(result)


def match_route(pattern: str, path: str) -> dict | None:
    """Параметры адреса по шаблону маршрута или None, если адрес не подходит.

    Учебная реализация того, что делает Django при разборе URL. Поддерживаются
    конвертеры `int`, `slug`, `str`; параметр без конвертера (`<name>`)
    считается `str`. `int` захватывает только ASCII-цифры, `slug` — латиницу,
    цифры, `-` и `_`, `str` — любые символы, кроме `/`.

    Args:
        pattern: Шаблон маршрута, например «events/<slug:slug>/».
        path: Адрес без ведущего слэша, например «events/python-meetup/».

    Returns:
        Словарь параметров, где значения `int`-конвертера — числа, остальные —
        строки. Пустой словарь, если шаблон без параметров. `None`, если путь
        не подходит под шаблон целиком.

    Examples:
        >>> match_route("events/<slug:slug>/", "events/python-meetup/")
        {'slug': 'python-meetup'}
        >>> match_route("events/<int:id>/", "events/5/")
        {'id': 5}
        >>> match_route("events/<int:id>/", "events/abc/") is None
        True
        >>> match_route("about/", "about/")
        {}

    Note:
        Дублирующиеся имена параметров (`<int:id>/<int:id>/`) приводят к ошибке
        компиляции регулярного выражения — как и в Django при загрузке urls.py.
    """
    parts: list[str] = []
    casters: dict[str, type] = {}
    pos = 0

    for m in _PARAM_RE.finditer(pattern):
        parts.append(re.escape(pattern[pos : m.start()]))  # литерал — экранируем

        converter = m.group("converter") or "str"
        name = m.group("name")
        regex, cast = _CONVERTERS[converter]

        parts.append(f"(?P<{name}>{regex})")
        casters[name] = cast
        pos = m.end()

    parts.append(re.escape(pattern[pos:]))

    found = re.compile("".join(parts)).fullmatch(path)
    if found is None:
        return None
    return {name: cast(found.group(name)) for name, cast in casters.items()}


def build_querystring(current: dict, **changes) -> str:
    """Строка запроса: текущие параметры с изменениями (None удаляет ключ).

    Поведение аналогично тегу шаблона `{% querystring %}` в Django: сохраняет
    остальные параметры адреса при изменении одного из них. Порядок ключей —
    сначала ключи из `current` в исходном порядке, затем новые из `changes`
    в порядке аргументов. Замена существующего ключа позицию не меняет.

    Args:
        current: Текущие параметры адреса (например, `request.GET.dict()`).
            Не изменяется — внутри создаётся копия.
        **changes: Новые значения параметров. Ключ добавляется или заменяется;
            значение `None` удаляет ключ.

    Returns:
        Строка запроса с ведущим «?», закодированная через
        `urllib.parse.urlencode` (кириллица — в UTF-8 percent-encoding).
        Пустая строка, если после изменений параметров не осталось.

    Examples:
        >>> build_querystring({"city": "Казань"}, page=2)
        '?city=%D0%9A%D0%B0%D0%B7%D0%B0%D0%BD%D1%8C&page=2'
        >>> build_querystring({"city": "Казань", "page": "2"}, page=None)
        '?city=%D0%9A%D0%B0%D0%B7%D0%B0%D0%BD%D1%8C'
        >>> build_querystring({"page": "2"}, page=None)
        ''

    Note:
        Удаляется только `None`. Пустая строка, `0` и `False` остаются
        как валидные значения и попадают в строку запроса.
    """
    result = dict(current)

    for key, value in changes.items():
        if value is None:
            result.pop(key, None)
        else:
            result[key] = value

    if not result:
        return ""
    return "?" + urlencode(result)


def get_int_param(params: dict, name: str, default: int = 1, min_value: int = 1) -> int:
    """Целое число из GET-параметра: мусор - default, меньше минимума - min_value.
    
    Значения в `request.GET` всегда приходят строками, а пользователь может
    прислать что угодно (`?page=abc`, `?page=-5`, `?page=`). Функция приводит
    значение к `int`, подставляя `default` при отсутствии параметра, пустом
    значении или нецелом числе, и `min_value` при числе меньше минимума.
    Пробелы по краям значения допускаются.

    Args:
        params: Словарь параметров запроса (как `request.GET`); значения — строки.
        name: Имя параметра.
        default: Значение по умолчанию, если параметра нет или он не целый.
            По умолчанию 1.
        min_value: Нижняя граница; меньшие значения заменяются на неё.
            По умолчанию 1.

    Returns:
        Целое число — значение параметра, `min_value` при значении меньше
        минимума или `default` при мусоре/отсутствии.

    Examples:
        >>> get_int_param({"page": "3"}, "page")
        3
        >>> get_int_param({"page": "abc"}, "page")
        1
        >>> get_int_param({"page": "-5"}, "page")
        1
        >>> get_int_param({}, "limit", default=10)
        10
        >>> get_int_param({"limit": "  7  "}, "limit")
        7
        >>> get_int_param({"limit": "3"}, "limit", min_value=5)
        5

    Note:
        Разбор через `int()` согласован с ним по определению: что `int()` не
        примет — уходит в `default`. Это надёжнее `str.isdigit()`, который
        Unicode-aware и пропускает символы вроде «²» и «٣», на которых `int()`
        падает или ведёт себя неочевидно.
    """
    raw = params.get(name)
    if raw is None:
        return default
    text = str(raw).strip()
    if not text:
        return default
    try:
        value = int(text)
    except ValueError:
        return default

    return max(value, min_value)
