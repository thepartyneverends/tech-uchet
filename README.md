# Учёт оборудования технологической сети

Курсовая работа по проектированию информационных систем. FastAPI отдаёт HTML и JSON, PostgreSQL хранит объекты, щиты, устройства и сигналы. Показания задаёт администратор. К производственной сети приложение не подключается.

## Запуск в Ubuntu 24.04

### 1. Получите проект и установите зависимости

```bash
sudo apt update
sudo apt install git python3-venv postgresql
sudo systemctl enable --now postgresql
cd ~
git clone https://github.com/thepartyneverends/tech-uchet.git
cd tech-uchet
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Если проект уже клонирован, перейдите в его папку и выполните `git pull --ff-only origin main` вместо повторного клонирования. После обновления снова установите зависимости в окружение проекта.

### 2. Создайте отдельную базу через терминал

Выполните `sudo -u postgres psql`. Для новой установки введите команды ниже. Команда `\password` дважды запросит новый пароль локальной роли. Если роль или база уже существуют, пропустите соответствующий шаг.

```sql
CREATE ROLE tech_admin LOGIN;
\password tech_admin
CREATE DATABASE tech_uchet OWNER tech_admin;
\q
```

Если вы ранее запускали старый стенд через run_ubuntu.py, его данные остаются в отдельном экземпляре PostgreSQL. В новую базу они автоматически не переносятся.

### 3. Настройте подключение

```bash
cp -n .env.example .env
chmod 600 .env
nano .env
```

Укажите пароль роли tech_admin в DB_PASSWORD. Для значений с пробелами и символом # используйте одинарные кавычки. Локальный файл .env исключён из Git. В app/config.py функция load_dotenv читает его из корня проекта. Переменные окружения имеют приоритет. Если задан DATABASE_URL, приложение подключается по нему вместо DB_HOST, DB_PORT, DB_NAME, DB_USER и DB_PASSWORD.

### 4. Запустите приложение

```bash
python -m app.main
```

В PyCharm откройте корень проекта, выберите интерпретатор .venv/bin/python и запустите [app/main.py](app/main.py) кнопкой Run. Используйте один способ запуска за раз.

В браузере Ubuntu откройте [план](http://127.0.0.1:8000/), [Swagger](http://127.0.0.1:8000/docs) или [ReDoc](http://127.0.0.1:8000/redoc). При TECH_LOCAL=1 логины admin, master и operator используют учебный пароль `demo26`. Остановка через Ctrl+C. Повторный запуск из корня проекта выполняется командой `.venv/bin/python -m app.main`.

### 5. Проверьте данные

При запуске сервер выполняет [schema.sql](data/schema.sql) и [seed.sql](data/seed.sql) в одной транзакции. В новой базе появятся 4 объекта, 4 щита, 16 устройств и 15 записей каналов. Повторный запуск сохраняет правки. Если хотите выполнить SQL самостоятельно перед первым запуском, используйте следующую команду.

```bash
psql -h 127.0.0.1 -U tech_admin -d tech_uchet -v ON_ERROR_STOP=1 -1 -f data/schema.sql -f data/seed.sql
```

Для проверки связи с PostgreSQL откройте [healthz](http://127.0.0.1:8000/healthz). Команда `.venv/bin/python -m unittest discover -s tests -v` запускает тесты в отдельной временной схеме учебной базы.

## Сопоставление с дипломом

В [дипломном проекте](https://github.com/thepartyneverends/km-functions-analyzer/blob/main/app/core/data_loader.py) DataLoader читает файл JSON. В курсовой DataLoader читает таблицы PostgreSQL через [connect](app/core/database.py). Справочник моделей остаётся в JSON. Роль PostgreSQL tech_admin используется сервером для работы с базой. Права пользователей интерфейса проверяют обработчики FastAPI.

Основа для сравнения — [km-functions-analyzer, версия bc79420](https://github.com/thepartyneverends/km-functions-analyzer/tree/bc79420). Откройте две папки app рядом. Начните с первых двух строк таблицы.

| Диплом | Курсовая | Задача |
|---|---|---|
| [app/main.py](https://github.com/thepartyneverends/km-functions-analyzer/blob/bc79420/app/main.py) | [app/main.py](app/main.py) | Создание FastAPI, семь вызовов include_router, StaticFiles, главная страница, проверка сервиса, Uvicorn |
| app/config.py | [app/config.py](app/config.py) | Пути от корня проекта, параметры API, хост, порт |
| data/hh_km_vacancies.json | [data/models.json](data/models.json), [data/schema.sql](data/schema.sql) | Каталог моделей и структура базы |
| app/api/routers/vacancies.py | [app/api/routers/devices.py](app/api/routers/devices.py) | Запрос списка и карточки устройства |
| Параметры limit и offset у vacancies | [app/api/routers/events.py](app/api/routers/events.py) | Постраничное чтение журнала, например GET /api/v1/events/?limit=10&offset=0 |
| app/api/dependencies.py | [app/api/dependencies.py](app/api/dependencies.py) | Общая проверка сессии через Depends |
| app/core/data_loader.py | [app/core/data_loader.py](app/core/data_loader.py) | Класс DataLoader, экземпляр data_loader и функция доступа |
| app/core/vacancy_processor.py | [app/core/equipment_processor.py](app/core/equipment_processor.py) | Подготовка данных плана, щита, прибора и реестра |
| app/models/vacancy.py и response.py | [equipment.py](app/models/equipment.py) и [response.py](app/models/response.py) | Входные формы и ответы Pydantic |
| app/static/pages/index.html и vacancies.html | [index.html](app/static/pages/index.html) и [registry.html](app/static/pages/registry.html) | План и реестр |
| app/static/js/main.js | [app/static/js/main.js](app/static/js/main.js) | API_BASE, fetchAPI и showToast |
| app/static/css/style.css | [app/static/css/style.css](app/static/css/style.css) | Общие цвета, шапка, таблицы и кнопки |

## Зачем понадобились отличия

- Перед первым запросом lifespan вызывает initialize. SQL-операции выполняются в рабочем потоке. Обработчики с синхронным psycopg объявлены через def, чтобы FastAPI мог выполнять их вне цикла событий.
- Сессия хранит роль. Сервер проверяет права при каждой операции. Полный снимок оборудования читается при каждом запросе, поскольку мастер может менять состав щита.
- Jinja2 собирает чертежи из шаблонов в app/templates. Страницы по-прежнему лежат в static/pages. Вынесенные CSS и JS можно открывать отдельно.
- Uvicorn получает путь app.main:app, поскольку запуск идёт из корня. GET /health отвечает как в дипломе. GET /healthz дополнительно выполняет SELECT 1. Старые ссылки вида /?d=2 перенаправляются на новую страницу.
- Для внешнего сервера используется Dockerfile. Оставьте TECH_LOCAL выключенным. Нужны HTTPS, DATABASE_URL, SESSION_SECRET от 32 символов и разные ADMIN_PASSWORD, MASTER_PASSWORD, OPERATOR_PASSWORD от 16 символов. Секреты передаются через окружение.

## Как разобрать один экран

Откройте резервуарный парк → ШУ-01 → АУ-101. В инструментах разработчика выберите «Сеть» и обновите страницу. Запрос /api/v1/devices/2 проходит через devices.py, get_cabinet в equipment_processor.py и DataLoader.load. В ответе сравните восемь позиций slots с двумя сигналами device.signals. Затем найдите showChannels в [device-script.js](app/static/js/device-script.js).

[Подробный разбор для защиты](DEFENSE.md)

## Проверка датчика

Откройте АУ-101 в щите ШУ-01. Под администратором выберите «Изменить» у AI 01. Диапазон уровня 10–90 % задан для демонстрации. Значение 72 отображается зелёным индикатором, 95 вызывает жёлтое предупреждение. При включении «Имитировать обрыв датчика» индикатор красный, вместо показания виден прочерк. После снятия отметки снова проверяется сохранённое число. Мастер и оператор видят изменения в открытой карточке после очередного запроса (примерно раз в три секунды).

Обновление существующей базы выполняется автоматически при запуске. Прежняя «Ошибка» канала трактуется как обрыв. Предупреждение вычисляется заново. Для известных названий используются демонстрационные пределы, для остальных начальный диапазон 0–100 расширяется до текущего значения, для битов по умолчанию 0–1. Проверьте границы своих датчиков после обновления.

## Диагностика устройств

Состав объектов на плане фиксирован. Мастер и администратор могут добавлять щиты и устройства в существующие объекты. Администратор задаёт напряжение и температуру каждого устройства, для блока питания также задаёт ток. Мощность нагрузки вычисляется по напряжению и току. Устройства независимы, изменение блока питания не переключает остальные модули.

Для демонстрации приняты границы ±10 % от 24 или 12 В включительно и диапазон температур 30–80 °C включительно. Ниже 30 °C отображается «Низкая температура», выше 80 °C — «Перегрев». При двух отклонениях карточка показывает оба, в сводке приоритет у сбоя питания. Это условные значения учебного стенда. При первом запуске прежние состояния перегрева и сбоя питания переводятся в числа. Состояние «Нет связи» больше не моделируется.
