# Виртуальный коворкинг · ЛР4

[![Проверки main](https://github.com/Andrey787878/lr4-virtual-coworking/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Andrey787878/lr4-virtual-coworking/actions/workflows/ci.yml)
[Релизы](https://github.com/Andrey787878/lr4-virtual-coworking/releases) · [История разработки](https://github.com/Andrey787878/lr4-virtual-coworking/commits/main/)

**Вариант 20.** Как обработать фоновое задание ровно один раз на стенде,
если первый процесс потерял ответ? Воркер сохраняет исходный ID операции
и после перезапуска сверяет результат. Демонстрация заканчивается двумя
записями о попытках и одной записью о выполненной операции.

## Веб-демонстрация TASK-002

[Открытая карточка № 4](https://github.com/Andrey787878/lr4-virtual-coworking/issues/4) · [План](openspec/changes/task-002-web/tasks.md) · [Проверки](.ai-log/TASK-002.md)

На Windows после установки пакета в .venv выполните из корня проекта в PowerShell 7.2 или новее следующую команду. Если PostgreSQL 18 или OpenSSL установлены в других каталогах, укажите свои пути.

~~~powershell
./tools/demo.ps1 -Python ./.venv/Scripts/python.exe -PgBin 'D:/PostgreSQL/18/bin' -OpenSsl 'C:/Program Files/Git/usr/bin/openssl.exe'
~~~

Сценарий создаст отдельную временную БД и выведет адрес HTTPS и Job ID. Введите этот ID на главной странице. Сначала отобразится попытка без подтверждения. Нажмите Enter в терминале и дождитесь автоматического обновления страницы. Вторая попытка покажет результат сверки. Следующий Enter остановит стенд и удалит его временную БД. Сертификат стенда самоподписанный. Для обычного HTTPS с доверенным сертификатом используйте настройки ниже.

Веб-слой доступен для локального показа только по ID стендового задания. Полная матрица AC-30 и нагрузка POL-13 открыты. Ветки TASK-001 и TASK-044 приняты отдельно.


## Карточки и независимое ревью

| Задача | Подзадачи OpenSpec | Проверка и решение |
| --- | --- | --- |
| [TASK-001 · Каркас и БД](https://github.com/Andrey787878/lr4-virtual-coworking/issues/1) | [План](openspec/changes/task-001-foundation/tasks.md) | [Отказ подключения к БД](.ai-log/TASK-001.md#L111) |
| [TASK-044 · Фоновая очередь](https://github.com/Andrey787878/lr4-virtual-coworking/issues/2) | [План](openspec/changes/task-044-outbox/tasks.md) | [Изоляция демо-адаптера](.ai-log/TASK-044.md#L87) |

TASK-001 даёт TASK-044 общую PostgreSQL, механизм миграций и точку запуска
воркера. [Граф зависимостей ЛР3](context/lr3/planning/dependencies.md)
показывает место обеих задач в проекте.

Реализацию и независимое ревью выполняли в разных сеансах Codex CLI.
После приёмки ветки объединили локально. Карточки GitHub содержат
сводки из журналов и ссылки на исправления.

Поставка содержит web-процесс и отдельный worker одной версии. Оба используют
`DATABASE_URL` и общую PostgreSQL. Web readiness вызывает прикладной сценарий;
проверку соединения и версии схемы выполняет инфраструктурный адаптер.

## Установка и локальный запуск

Нужны Python 3.12 и PostgreSQL 18 (или совместимая поддерживаемая версия).
Установите пакет с инструментами разработки:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

Задайте `DATABASE_URL` в окружении запускающего процесса. `.env.example`
перечисляет доступные параметры, но пакет не загружает `.env` автоматически.
Например, из PowerShell в корне проекта:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
$env:DATABASE_URL = "postgresql://localhost:5432/lr4"
$env:APP_HOST = "127.0.0.1"
$env:APP_PORT = "8000"
$env:HTTPS_ORIGIN = "https://localhost:8443"
openssl req -x509 -newkey rsa:3072 -nodes `
  -keyout .\localhost-key.pem -out .\localhost-cert.pem -days 30 `
  -subj "/CN=localhost" -addext "subjectAltName=DNS:localhost"
$env:TLS_CERT_FILE = (Resolve-Path .\localhost-cert.pem).Path
$env:TLS_KEY_FILE = (Resolve-Path .\localhost-key.pem).Path
lr4-migrate
lr4-web
```

`lr4-web` запускает два слушателя с указанным сертификатом: HTTP на
`APP_HOST:APP_PORT` (здесь `127.0.0.1:8000`) служит только для перенаправления
GET/HEAD на фиксированный `HTTPS_ORIGIN` и для readiness `GET/HEAD
/health/ready`; HTTPS на порту из `HTTPS_ORIGIN` (здесь `8443`) обслуживает
страницы и API. Остальные HTTP-методы получают 403. Браузер обычно покажет
предупреждение для созданного выше самоподписанного сертификата; для обычного
доступа используйте сертификат, доверенный клиентами. Для запуска обязательны
оба TLS-файла: задайте `TLS_CERT_FILE` и `TLS_KEY_FILE` вместе. Без любого из
них `lr4-web` завершится с понятной ошибкой до запуска слушателей.

В отдельном PowerShell окне запустите worker с теми же настройками БД:

```powershell
$env:DATABASE_URL = "postgresql://localhost:5432/lr4"
lr4-worker
```

Миграция `0002_durable_outbox` добавляет события, задания и журнал попыток.
Worker обрабатывает задания с атомарной арендой. `lr4-worker --once` выполняет
один проход и завершает процесс. Обычный запуск не включает демонстрационный
адаптер и не создаёт его таблицу. Для стендовых заданий запускайте worker с
явным флагом `--demo`, например `lr4-worker --demo --once`. Новые обработчики
подключаются через объявленный `JobAdapter` и регистрацию в composition root.
`enqueue(connection, ...)` использует
переданное соединение/транзакцию и не выполняет скрытый commit.

Для развертывания соберите wheel (`python -m build`) и установите его в целевое
Python 3.12 окружение. Перед запуском задайте `DATABASE_URL`.

## Воспроизводимая демонстрация

> Тест очищает таблицы очереди. Не используйте базу с ценными данными.

Выполните из каталога проекта на отдельной пустой тестовой БД PostgreSQL.
Тест применит миграции самостоятельно. Укажите адрес своей тестовой базы.

```powershell
$env:TEST_DATABASE_URL = "postgresql://localhost:5432/lr4_task044_test"
python -m pytest -v `
  tests/test_postgres_integration.py::test_outbox_transaction_restart_reconcile_retry_and_lease_fencing
```

Таблицу `demo_adapter_effects` подготавливает интеграционный тест. Сам адаптер
не выполняет DDL при инициализации; его можно включить только параметром `--demo`.

Тест в одной транзакции записывает стендовое предметное изменение, событие и
задание, а также подтверждает откат. Затем отдельный worker-процесс записывает
эффект в независимую таблицу `demo_adapter_effects` по ID и теряет ответ.
Второй процесс сверяет тот же ID. Наблюдаемый итог: `accepted`, попытки
`unknown` → `accepted`, одна строка эффекта. Устойчивое состояние хранится в
PostgreSQL, не в памяти worker.

Стендовый адаптер обеспечивает уникальность по ID ограничением PostgreSQL и
`ON CONFLICT`. На реальном провайдере гарантия единственного эффекта зависит от
его контракта идемпотентности и сверки. Эта поставка не реализует предметные
бронирования, платежи, календарь и внешних провайдеров.

## Полный прогон

> **Важно.** Тесты очищают таблицы очереди. Используйте две разные пустые
> тестовые БД без ценных данных. После демонстрации для полного прогона
> создайте свежие базы. Не используйте рабочую БД.

Создайте базы lr4_test и lr4_upgrade, доступные текущему пользователю
PostgreSQL, либо подставьте свои адреса. Для проверки спецификаций нужен
OpenSpec 2.4.1.

```powershell
$env:TEST_DATABASE_URL = "postgresql://localhost:5432/lr4_test"
$env:UPGRADE_DATABASE_URL = "postgresql://localhost:5432/lr4_upgrade"
python -m build --outdir ../dist
python -m pytest -v
python -m ruff check .
$env:OPENSPEC_TELEMETRY = '0'
openspec validate --all --strict --no-interactive
```

Сквозной pytest запускает два отдельных worker-процесса и проверяет результат по
состоянию PostgreSQL. Backup/restore тестовой БД выполняется средствами
PostgreSQL (`pg_dump`/`pg_restore`) и не заменяет полный системный AC-29.

## Автоматические проверки

[Протоколы GitHub Actions](https://github.com/Andrey787878/lr4-virtual-coworking/actions/workflows/ci.yml)

При отправке изменений и создании pull request GitHub Actions собирает
пакет на Python 3.12, устанавливает wheel, запускает Ruff и pytest.
PostgreSQL 18 работает во временном контейнере. Для чистой установки
и обновления схемы используются разные базы данных.

### Производительность экрана статуса

Ветка TASK-002 использует Hypercorn для HTTP и HTTPS. При обновлении существующего окружения повторите установку пакета. Для чтения статусов выделен пул PostgreSQL на 2–12 соединений на процесс. Ожидание свободного соединения ограничено одной секундой, очередь ожидания ограничена 48 запросами.

В коротком локальном испытании на 350 клиентов получены все 1050 страниц, 95-й процентиль составил 16,1 мс. Условия и ограничения приведены в [журнале](.ai-log/TASK-002.md).
