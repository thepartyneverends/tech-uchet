# Учёт оборудования технологической сети

Курсовая работа по проектированию информационных систем. FastAPI отдаёт HTML и JSON, PostgreSQL хранит объекты, щиты, устройства и сигналы. Приложение имитирует показания, к производственной сети оно не подключается.

## Запуск в Ubuntu 24.04 x86_64

В терминале из корня проекта запустите `bash install.sh` от обычного пользователя. Если проект лежит на общей папке VirtualBox, сначала скопируйте его в домашнюю папку Linux. При необходимости установщик запросит пароль sudo для установки PostgreSQL 16 и python3.12-venv. При отсутствии каталога wheels зависимости устанавливаются из интернета.

Скрипт создаёт .venv, запускает тесты на временной схеме и поднимает приложение. Откройте [план](http://127.0.0.1:5097/) или [Swagger](http://127.0.0.1:5097/docs) внутри Ubuntu. В локальном режиме для всех трёх ролей по умолчанию действует учебный пароль `demo26`. Остановка через Ctrl+C.

Для повторного запуска откройте корневую папку в PyCharm, выберите существующий интерпретатор .venv/bin/python и запустите [run_ubuntu.py](run_ubuntu.py). Скрипт управляет отдельным экземпляром PostgreSQL 16 в ~/.local/share/tech-uchet, подключается через Unix-сокет и передаёт управление app.main:app. Повторный запуск сохраняет данные. Пустая база получает четыре объекта, четыре щита и 16 устройств. Для тестов выполните `.venv/bin/python run_ubuntu.py --test`.

Если PostgreSQL уже настроен, укажите DATABASE_URL для отдельной учебной базы и TECH_LOCAL=1 в окружении. Из корня проекта с активным виртуальным окружением выполните `python -m app.main`. В PyCharm это конфигурация Python с именем модуля `app.main`. В таком режиме сервер PostgreSQL должен работать заранее.

## Сопоставление с дипломом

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
