# Каркас ЛР4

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
Запустите миграции, затем web и worker в отдельных терминалах:

```powershell
lr4-migrate
lr4-web
lr4-worker
```

Миграция `0002_durable_outbox` добавляет события, задания и журнал попыток.
Worker обрабатывает задания с атомарной арендой. `lr4-worker --once` выполняет
один проход и завершает процесс. В поставке зарегистрирован демонстрационный
consumer `demo`; новые обработчики подключаются через объявленный `JobAdapter`
и регистрацию в composition root. `enqueue(connection, ...)` использует
переданное соединение/транзакцию и не выполняет скрытый commit.

Для развертывания соберите wheel (`python -m build`) и установите его в целевое
Python 3.12 окружение. Перед запуском задайте `DATABASE_URL`.

## Воспроизводимая демонстрация

Выполните из каталога проекта на выделенной пустой тестовой PostgreSQL, уже
обновлённой до head:

```powershell
$env:TEST_DATABASE_URL = "postgresql://.../lr4_task044_test"
../task001-venv/Scripts/python.exe -m pytest -v `
  tests/test_postgres_integration.py::test_outbox_transaction_restart_reconcile_retry_and_lease_fencing
```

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

Полный набор проверок запускается на выделенных пустых БД PostgreSQL через
`TEST_DATABASE_URL` и `UPGRADE_DATABASE_URL`. Команды сборки, тестов и анализа:

```powershell
../task001-venv/Scripts/python.exe -m build --outdir ../task044-build
../task001-venv/Scripts/python.exe -m pytest -v
../task001-venv/Scripts/python.exe -m ruff check .
$env:OPENSPEC_TELEMETRY = '0'
../tools/openspec/openspec.exe validate task-044-outbox --strict --json
```

Сквозной pytest запускает два отдельных worker-процесса и проверяет результат по
состоянию PostgreSQL. Backup/restore тестовой БД выполняется средствами
PostgreSQL (`pg_dump`/`pg_restore`) и не заменяет полный системный AC-29.

## Проверки разработчика

```powershell
python -m build
pytest
ruff check .
```

Интеграционные тесты используют `TEST_DATABASE_URL` и `UPGRADE_DATABASE_URL`
для двух отдельных пустых тестовых БД. Тесты не создают базы или кластеры.
