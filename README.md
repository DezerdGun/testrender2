# Matnchi — разбор текста

Сервис на **Python + FastAPI**: считает статистику текста, показывает частые слова
и переводит узбекский между лотином и кириллицей.

Интерфейс рендерится на сервере через Jinja2 — форма работает **без единой строчки
JavaScript**. Тот же разбор доступен как JSON API.

```
testrender2/
├── render.yaml       # Blueprint для Render
├── requirements.txt
├── runtime.txt       # версия Python
├── main.py           # FastAPI: страница + JSON API
├── analyzer.py       # вся логика разбора и транслитерации
├── templates/        # Jinja2
└── static/           # CSS
```

## Локальный запуск

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload      # http://localhost:8000
```

Автодокументация FastAPI — на `/docs`.

## API

| Метод | Путь | Что делает |
|---|---|---|
| `GET`  | `/`            | HTML-страница с формой |
| `POST` | `/`            | Разбор из формы, ответ — та же страница с результатом |
| `POST` | `/api/analyze` | Разбор в JSON: `{"text": "..."}` |
| `GET`  | `/api/health`  | Статус сервиса и аптайм |
| `GET`  | `/docs`        | Swagger UI |

Запустить можно тремя способами — все три эквивалентны:
`uvicorn main:app`, `python main.py`, либо через Docker-образ платформы.

```bash
curl -X POST http://localhost:8000/api/analyze \
  -H 'Content-Type: application/json' \
  -d '{"text":"Salom dunyo! Bu oddiy matn."}'
```

Ответ:

```json
{
  "characters": 27, "words": 5, "unique_words": 5,
  "sentences": 2, "paragraphs": 1, "reading_seconds": 2,
  "top_words": [{"word": "salom", "count": 1}],
  "script": "latin",
  "transliterated": "Салом дунё! Бу оддий матн."
}
```

## Деплой на Render

**Вариант 1 — Blueprint.** Render → **New** → **Blueprint** → выбрать репозиторий.
Render прочитает `render.yaml` и создаст сервис сам.

**Вариант 2 — вручную.** Render → **New** → **Web Service**:

| Поле | Значение |
|---|---|
| Runtime | Python 3 |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn main:app --host 0.0.0.0 --port $PORT` |
| Health Check Path | `/api/health` |

## Деплой на другие PaaS (deployuz и подобные)

Платформы, которые сами генерируют Dockerfile, часто ставят `CMD ["python", "main.py"]`
и **игнорируют** `startCommand` из blueprint. Поэтому `main.py` умеет запускать себя сам:

```bash
python main.py           # слушает 0.0.0.0:8000
PORT=5000 python main.py # или порт из переменной окружения
```

Порт берётся из `PORT`, по умолчанию 8000 — совпадает с `EXPOSE 8000`,
который такие платформы прописывают в сгенерированный Dockerfile.

## Что важно знать

- **Порт и хост.** `--host 0.0.0.0 --port $PORT` обязательны: Render выдаёт порт сам,
  а на `127.0.0.1` health check не достучится.
- **Версия Python** задаётся файлом `runtime.txt` и переменной `PYTHON_VERSION`.
  Оставлять их рассинхронизированными не стоит.
- **Состояния нет.** Сервис ничего не хранит между запросами — засыпание контейнера
  на free-плане ничего не ломает, кроме задержки в ~30–50 секунд на первый запрос.
- **`MAX_CHARS`** ограничивает размер входного текста (по умолчанию 20 000 символов),
  чтобы один большой запрос не съел память инстанса.
- **Транслитерация** покрывает узбекский алфавит, включая диграфы `sh`, `ch`, `o‘`, `g‘`,
  и сохраняет регистр первой буквы. Это не полноценный лингвистический движок:
  омографы и заимствования могут переводиться буквально.
