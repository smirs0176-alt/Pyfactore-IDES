"""Клиент Gemini (REST, только стандартная библиотека). Ключ берётся из настроек IDE, в код он не вшит."""
import json
import re
import urllib.error
import urllib.request

DEFAULT_MODEL = "gemini-2.5-flash"
URL = "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent"

SYSTEM = ("Ты — ИИ-помощник внутри IDE PyFactor. Отвечай по-русски, коротко и по делу. "
          "Когда нужен код — давай один законченный блок в тройных кавычках ``` с названием языка. "
          "Если пользователь прислал ошибку или свой код — найди причину и дай исправленный код.")

# смешные слова, которые всплывают, пока ИИ «пишет код»
FUN_WORDS = [
    "Завариваю кофе для процессора…", "Уговариваю переменные вести себя хорошо…",
    "Ищу пропавшую точку с запятой…", "Кормлю нейроны печеньками…",
    "Отлаживаю отладчик…", "Спрашиваю у утки-отладчика…", "Компилирую вдохновение…",
    "Рефакторю реальность…", "Спорю с индентацией…", "Считаю нули и единицы…",
    "Копирую со StackOverflow (шучу)…", "Разгоняю мысли до 60 FPS…",
    "Выращиваю дерево синтаксиса…", "Гуглю как выйти из vim…", "Негоциирую с багами…",
    "Прогреваю тензоры…", "Расчёсываю циклы…", "Нахожу смысл в рекурсии (см. рекурсию)…",
    "Паркую скобки по парам…", "Подкручиваю гайки в функции…", "Шепчу заклинания на Python…",
    "Дрессирую списки…", "Протираю пыль с алгоритмов…", "Взламываю матрицу (легально)…",
    "Переименовываю x в нормальное имя…", "Добавляю щепотку магии…", "Тестирую на кошках (виртуальных)…",
    "Бужу спящий Gemini…", "Строю мостик между идеей и кодом…", "Ловлю исключения сачком…",
    "Заряжаю пиксели энергией…", "Разгадываю чужие комментарии…", "Пишу код, а не роман…",
    "Ставлю пробелы, а не табы (война!)…", "Нюхаю код — пахнет багами…", "Ещё секундочку, почти готово…",
]


class GeminiError(Exception):
    pass


def ask(key, prompt, model=DEFAULT_MODEL, history=None, timeout=90):
    """Отправляет запрос; history — список (роль, текст) с ролями 'user' / 'model'. Возвращает текст ответа."""
    if not key:
        raise GeminiError("Нет ключа Gemini. Вставь его: ⚙ → «Ключ Gemini».")
    contents = [{"role": r, "parts": [{"text": t}]} for r, t in (history or [])]
    contents.append({"role": "user", "parts": [{"text": prompt}]})
    body = {"systemInstruction": {"parts": [{"text": SYSTEM}]}, "contents": contents}
    req = urllib.request.Request(URL % (model or DEFAULT_MODEL), data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json", "x-goog-api-key": key})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as ex:
        txt = ex.read().decode("utf-8", "ignore")
        try:
            txt = json.loads(txt)["error"]["message"]
        except Exception:
            pass
        hint = {400: "неверный запрос или имя модели", 401: "ключ не подошёл", 403: "ключ не подошёл или нет доступа",
                404: "такой модели нет — смени имя модели", 429: "слишком много запросов, подожди"}.get(ex.code, "")
        raise GeminiError("Gemini %s%s: %s" % (ex.code, " (%s)" % hint if hint else "", txt[:200]))
    except Exception as ex:
        raise GeminiError("Нет связи с Gemini: %s" % ex)
    try:
        parts = data["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in parts).strip()
    except (KeyError, IndexError):
        reason = (data.get("promptFeedback") or {}).get("blockReason", "пустой ответ")
        raise GeminiError("Gemini не ответил: %s" % reason)


CODE = re.compile(r"```[\w+#-]*\n(.*?)```", re.S)


def code_blocks(text):
    return [m.strip("\n") for m in CODE.findall(text)]
