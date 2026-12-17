# Зависимости и порядок выполнения

Стрелка A → B: результат A нужен для B. Номер карточки не задаёт порядок. В графе сохранены непосредственно используемые результаты; избыточные технические связи убраны, более ранние предшественники учитываются транзитивно.
Граф: 78 узлов и 205 прямых связей.

## Полный граф
```mermaid
flowchart TD
  subgraph M1["Основа проекта"]
    foundation["TASK-001: Каркас приложения и основная база данных"]
    web_shell["TASK-002: Серверный веб-каркас и HTML-навигация"]
    security_baseline["TASK-003: Базовая защита соединений и секретов"]
  end
  subgraph M2["Учётные записи и полномочия"]
    auth_guard["TASK-004: Сессии и серверная проверка доступа"]
    accounts["TASK-005: Регистрация по российскому мобильному номеру"]
    profile["TASK-006: Профиль и личные данные пользователя"]
    role_admin["TASK-007: Назначение ролей и блокировка входа"]
    account_login["TASK-069: Вход по одноразовому SMS-коду"]
    account_recover["TASK-070: Восстановление доступа"]
    cabinet_data["TASK-076: Предметные данные личного кабинета"]
  end
  subgraph M3["Каталог и расписание"]
    catalog_data["TASK-008: Хранение каталога ресурсов"]
    catalog_view["TASK-009: Поиск и просмотр каталога и календаря"]
    resource_schedule["TASK-010: Расписание, доступность и история ресурсов"]
    resource_admin["TASK-011: Администрирование ресурсов"]
    tariff_promo["TASK-012: Тарифы и акции для обычной брони"]
  end
  subgraph M4["Управление бронированиями"]
    booking_data["TASK-013: Данные брони и история состояний"]
    booking_reserve["TASK-014: Расчёт и создание обычного резерва"]
    booking_price_snapshot["TASK-015: Расчёт стоимости обычного резерва"]
    booking_status["TASK-016: Статус брони и его отображение"]
    booking_expire["TASK-017: Истечение резерва и освобождение ресурса"]
    booking_cancel["TASK-018: Отмена брони и инициирование возврата"]
    booking_move["TASK-019: Перенос через отмену и новую бронь"]
    booking_conflict_guard["TASK-020: Атомарная проверка конфликта ресурса"]
    booking_confirmation["TASK-021: Интерфейс подтверждения брони"]
    booking_complete["TASK-022: Завершение брони по окончании посещения"]
  end
  subgraph M5["Платежи и возвраты"]
    payment_order["TASK-023: Создание онлайн-заказа для брони"]
    payment_confirm["TASK-024: Проверка результата онлайн-платежа"]
    payment_reject["TASK-025: Отказ шлюза и повтор оплаты"]
    payment_desk_choose["TASK-026: Выбор оплаты на стойке"]
    payment_desk_capture["TASK-027: Зачёт оплаты на стойке"]
    refund_request["TASK-028: Постановка полного онлайн-возврата"]
    refund_execute["TASK-029: Онлайн-исполнение и сверка возврата"]
    refund_deadline["TASK-030: Независимый контроль пятиминутного срока"]
    refund_cash["TASK-031: Полный возврат по кассовой оплате"]
    payment_gateway["TASK-032: Адаптер российского платёжного шлюза"]
  end
  subgraph M6["Абонементы"]
    subscription_purchase_order["TASK-033: Ручной заказ на покупку абонемента"]
    subscription_purchase_activate["TASK-034: Активация ручной покупки абонемента"]
    subscription_consent["TASK-035: Согласие и настройка автопродления"]
    subscription_token_lifecycle["TASK-036: Получение, хранение и удаление токена шлюза"]
    subscription_renew["TASK-037: Автоматический заказ и продление абонемента"]
    subscription_visit["TASK-038: Атомарная запись по абонементу"]
    subscription_price["TASK-039: Управление ценой абонемента"]
  end
  subgraph M7["Доступ в помещение"]
    access_pass["TASK-040: Выпуск QR подтверждённой брони"]
    access_decision["TASK-041: Проверка права входа и передача событий СКУД"]
    access_manual["TASK-042: Ручной проход при сбое СКУД"]
    access_log["TASK-043: Журнал проходов и обращений по СКУД"]
    qr_admin["TASK-071: Административное управление QR"]
    nfc_admin["TASK-072: Привязка и отвязка NFC-карты"]
  end
  subgraph M8["Уведомления и фоновые задания"]
    outbox["TASK-044: Общая очередь фоновых заданий"]
    notify_delivery["TASK-045: Доставка SMS и электронной почты"]
    notification_events["TASK-046: События уведомлений и напоминание о посещении"]
  end
  subgraph M9["Внешний календарь"]
    calendar_connect["TASK-047: Подключение Яндекс Календаря"]
    calendar_sync["TASK-048: Синхронизация подтверждённых и отменённых броней"]
    calendar_failure["TASK-049: Обработка сбоя синхронизации календаря"]
  end
  subgraph M10["Отзывы и модерация"]
    review_submit["TASK-050: Создание отзыва по завершённой брони"]
    review_moderation["TASK-051: Автоматический анализ и маршрутизация отзывов"]
    review_manual["TASK-073: Ручная модерация отзывов"]
  end
  subgraph M11["Поддержка и аудит"]
    support["TASK-052: Обращения пользователя и обработка поддержки"]
    support_faults["TASK-053: Регистрация технических сбоев интеграций"]
    audit["TASK-054: Журнал административных действий"]
    integration_admin["TASK-077: Настройка и управление операциями адаптеров"]
  end
  subgraph M12["Отчётность"]
    reports_period["TASK-055: Выбор отчётного периода"]
    reports_calculate["TASK-056: Формирование сводного отчёта"]
    report_export["TASK-057: Экспорт готового отчёта в PDF и CSV"]
    reports_raw_data["TASK-058: Независимая выгрузка исходных данных"]
    reports_access_roles["TASK-059: Ролевое ограничение отчётов и выгрузок"]
  end
  subgraph M13["Эксплуатация и защита данных"]
    ops_security_deployment["TASK-060: Подготовка защищённого эксплуатационного контура"]
    ops_availability_monitor["TASK-061: Внешний монитор и расчёт доступности"]
    ops_backup_control["TASK-062: Резервное копирование и контроль свежести копий"]
    ops_recovery_drill["TASK-063: Стендовая проверка восстановления после отказа"]
    ops_history_retention["TASK-064: Очистка истории по срокам хранения"]
    infra_acceptance["TASK-074: Приёмка защищённой инфраструктуры"]
    security_acceptance["TASK-075: Приёмка прикладных механизмов безопасности"]
    deployment["TASK-078: Развёртывание приложения на подготовленном сервере"]
  end
  subgraph M14["Приёмка"]
    ops_load_profile["TASK-065: Нагрузочная проверка основных запросов при 300 и 350 пользователях"]
    ops_status_load_350["TASK-066: Отдельная нагрузочная проверка открытого статуса при 350 кабинетах"]
    acceptance_browser_e2e["TASK-067: Сквозная приёмка пользовательского сценария в целевых браузерах"]
    acceptance_functional["TASK-068: Сквозная функциональная приёмка по ТЗ"]
  end
  foundation --> web_shell
  web_shell --> security_baseline
  foundation --> auth_guard
  notify_delivery --> accounts
  accounts --> profile
  account_login --> profile
  accounts --> role_admin
  account_login --> role_admin
  foundation --> catalog_data
  web_shell --> catalog_view
  catalog_data --> catalog_view
  resource_schedule --> catalog_view
  catalog_data --> resource_schedule
  booking_conflict_guard --> resource_schedule
  auth_guard --> resource_admin
  role_admin --> resource_admin
  resource_schedule --> resource_admin
  audit --> resource_admin
  resource_admin --> tariff_promo
  accounts --> booking_data
  catalog_data --> booking_data
  auth_guard --> booking_reserve
  booking_price_snapshot --> booking_reserve
  booking_conflict_guard --> booking_reserve
  tariff_promo --> booking_price_snapshot
  booking_complete --> booking_status
  payment_confirm --> booking_status
  payment_reject --> booking_status
  payment_desk_capture --> booking_status
  booking_reserve --> booking_expire
  booking_data --> booking_cancel
  booking_status --> booking_move
  booking_cancel --> booking_move
  booking_data --> booking_conflict_guard
  booking_conflict_guard --> booking_confirmation
  booking_confirmation --> booking_complete
  booking_reserve --> payment_order
  payment_gateway --> payment_order
  booking_confirmation --> payment_confirm
  payment_order --> payment_confirm
  payment_gateway --> payment_confirm
  subscription_purchase_order --> payment_confirm
  payment_order --> payment_reject
  payment_confirm --> payment_desk_choose
  payment_reject --> payment_desk_choose
  payment_desk_choose --> payment_desk_capture
  booking_cancel --> refund_request
  payment_confirm --> refund_request
  refund_request --> refund_execute
  payment_gateway --> refund_execute
  refund_request --> refund_deadline
  booking_cancel --> refund_cash
  payment_desk_capture --> refund_cash
  security_baseline --> payment_gateway
  auth_guard --> subscription_purchase_order
  payment_gateway --> subscription_purchase_order
  subscription_price --> subscription_purchase_order
  payment_confirm --> subscription_purchase_activate
  auth_guard --> subscription_consent
  accounts --> subscription_consent
  subscription_price --> subscription_consent
  audit --> subscription_consent
  account_login --> subscription_consent
  payment_gateway --> subscription_token_lifecycle
  subscription_consent --> subscription_token_lifecycle
  payment_gateway --> subscription_renew
  subscription_purchase_activate --> subscription_renew
  subscription_token_lifecycle --> subscription_renew
  auth_guard --> subscription_visit
  resource_schedule --> subscription_visit
  booking_data --> subscription_visit
  booking_cancel --> subscription_visit
  booking_conflict_guard --> subscription_visit
  booking_confirmation --> subscription_visit
  subscription_purchase_activate --> subscription_visit
  auth_guard --> subscription_price
  role_admin --> subscription_price
  audit --> subscription_price
  booking_status --> access_pass
  subscription_visit --> access_pass
  subscription_visit --> access_decision
  access_pass --> access_decision
  qr_admin --> access_decision
  nfc_admin --> access_decision
  access_decision --> access_manual
  access_manual --> access_log
  foundation --> outbox
  support_faults --> notify_delivery
  booking_expire --> notification_events
  booking_cancel --> notification_events
  payment_desk_capture --> notification_events
  subscription_purchase_activate --> notification_events
  subscription_renew --> notification_events
  subscription_visit --> notification_events
  web_shell --> calendar_connect
  accounts --> calendar_connect
  account_login --> calendar_connect
  booking_status --> calendar_sync
  booking_cancel --> calendar_sync
  calendar_connect --> calendar_sync
  calendar_sync --> calendar_failure
  booking_status --> review_submit
  catalog_view --> review_moderation
  review_submit --> review_moderation
  audit --> support
  outbox --> support_faults
  support --> support_faults
  auth_guard --> audit
  web_shell --> reports_period
  accounts --> reports_period
  account_login --> reports_period
  booking_status --> reports_calculate
  refund_execute --> reports_calculate
  refund_cash --> reports_calculate
  subscription_visit --> reports_calculate
  reports_period --> reports_calculate
  reports_calculate --> report_export
  refund_execute --> reports_raw_data
  refund_cash --> reports_raw_data
  reports_period --> reports_raw_data
  web_shell --> reports_access_roles
  accounts --> reports_access_roles
  role_admin --> reports_access_roles
  report_export --> reports_access_roles
  reports_raw_data --> reports_access_roles
  account_login --> reports_access_roles
  security_baseline --> ops_security_deployment
  catalog_view --> ops_availability_monitor
  report_export --> ops_availability_monitor
  ops_security_deployment --> ops_availability_monitor
  deployment --> ops_availability_monitor
  ops_security_deployment --> ops_backup_control
  deployment --> ops_backup_control
  catalog_view --> ops_recovery_drill
  payment_confirm --> ops_recovery_drill
  ops_backup_control --> ops_recovery_drill
  ops_history_retention --> ops_recovery_drill
  account_login --> ops_recovery_drill
  deployment --> ops_recovery_drill
  refund_execute --> ops_history_retention
  refund_cash --> ops_history_retention
  access_log --> ops_history_retention
  review_submit --> ops_history_retention
  catalog_view --> ops_load_profile
  booking_status --> ops_load_profile
  payment_confirm --> ops_load_profile
  cabinet_data --> ops_load_profile
  deployment --> ops_load_profile
  booking_expire --> ops_status_load_350
  access_decision --> ops_status_load_350
  deployment --> ops_status_load_350
  profile --> acceptance_browser_e2e
  catalog_view --> acceptance_browser_e2e
  booking_status --> acceptance_browser_e2e
  payment_confirm --> acceptance_browser_e2e
  cabinet_data --> acceptance_browser_e2e
  deployment --> acceptance_browser_e2e
  security_acceptance --> acceptance_functional
  deployment --> acceptance_functional
  web_shell --> account_login
  auth_guard --> account_login
  accounts --> account_login
  profile --> account_recover
  account_login --> account_recover
  role_admin --> qr_admin
  access_pass --> qr_admin
  audit --> qr_admin
  role_admin --> nfc_admin
  audit --> nfc_admin
  role_admin --> review_manual
  review_moderation --> review_manual
  audit --> review_manual
  ops_security_deployment --> infra_acceptance
  ops_backup_control --> infra_acceptance
  subscription_renew --> security_acceptance
  reports_access_roles --> security_acceptance
  account_recover --> security_acceptance
  qr_admin --> security_acceptance
  nfc_admin --> security_acceptance
  review_manual --> security_acceptance
  infra_acceptance --> security_acceptance
  integration_admin --> security_acceptance
  profile --> cabinet_data
  booking_status --> cabinet_data
  refund_execute --> cabinet_data
  refund_cash --> cabinet_data
  subscription_renew --> cabinet_data
  subscription_visit --> cabinet_data
  ops_history_retention --> cabinet_data
  review_manual --> cabinet_data
  security_baseline --> integration_admin
  role_admin --> integration_admin
  refund_execute --> integration_admin
  notify_delivery --> integration_admin
  calendar_failure --> integration_admin
  support_faults --> integration_admin
  audit --> integration_admin
  booking_move --> deployment
  refund_deadline --> deployment
  notification_events --> deployment
  reports_access_roles --> deployment
  ops_security_deployment --> deployment
  account_recover --> deployment
  cabinet_data --> deployment
  integration_admin --> deployment
```

## Входящие зависимости
| Карточка | Предшественники |
|---|---|
| TASK-001 | Входящих зависимостей нет. |
| TASK-002 | TASK-001 |
| TASK-003 | TASK-002 |
| TASK-004 | TASK-001 |
| TASK-005 | TASK-045 |
| TASK-006 | TASK-005, TASK-069 |
| TASK-007 | TASK-005, TASK-069 |
| TASK-008 | TASK-001 |
| TASK-009 | TASK-002, TASK-008, TASK-010 |
| TASK-010 | TASK-008, TASK-020 |
| TASK-011 | TASK-004, TASK-007, TASK-010, TASK-054 |
| TASK-012 | TASK-011 |
| TASK-013 | TASK-005, TASK-008 |
| TASK-014 | TASK-004, TASK-015, TASK-020 |
| TASK-015 | TASK-012 |
| TASK-016 | TASK-022, TASK-024, TASK-025, TASK-027 |
| TASK-017 | TASK-014 |
| TASK-018 | TASK-013 |
| TASK-019 | TASK-016, TASK-018 |
| TASK-020 | TASK-013 |
| TASK-021 | TASK-020 |
| TASK-022 | TASK-021 |
| TASK-023 | TASK-014, TASK-032 |
| TASK-024 | TASK-021, TASK-023, TASK-032, TASK-033 |
| TASK-025 | TASK-023 |
| TASK-026 | TASK-024, TASK-025 |
| TASK-027 | TASK-026 |
| TASK-028 | TASK-018, TASK-024 |
| TASK-029 | TASK-028, TASK-032 |
| TASK-030 | TASK-028 |
| TASK-031 | TASK-018, TASK-027 |
| TASK-032 | TASK-003 |
| TASK-033 | TASK-004, TASK-032, TASK-039 |
| TASK-034 | TASK-024 |
| TASK-035 | TASK-004, TASK-005, TASK-039, TASK-054, TASK-069 |
| TASK-036 | TASK-032, TASK-035 |
| TASK-037 | TASK-032, TASK-034, TASK-036 |
| TASK-038 | TASK-004, TASK-010, TASK-013, TASK-018, TASK-020, TASK-021, TASK-034 |
| TASK-039 | TASK-004, TASK-007, TASK-054 |
| TASK-040 | TASK-016, TASK-038 |
| TASK-041 | TASK-038, TASK-040, TASK-071, TASK-072 |
| TASK-042 | TASK-041 |
| TASK-043 | TASK-042 |
| TASK-044 | TASK-001 |
| TASK-045 | TASK-053 |
| TASK-046 | TASK-017, TASK-018, TASK-027, TASK-034, TASK-037, TASK-038 |
| TASK-047 | TASK-002, TASK-005, TASK-069 |
| TASK-048 | TASK-016, TASK-018, TASK-047 |
| TASK-049 | TASK-048 |
| TASK-050 | TASK-016 |
| TASK-051 | TASK-009, TASK-050 |
| TASK-052 | TASK-054 |
| TASK-053 | TASK-044, TASK-052 |
| TASK-054 | TASK-004 |
| TASK-055 | TASK-002, TASK-005, TASK-069 |
| TASK-056 | TASK-016, TASK-029, TASK-031, TASK-038, TASK-055 |
| TASK-057 | TASK-056 |
| TASK-058 | TASK-029, TASK-031, TASK-055 |
| TASK-059 | TASK-002, TASK-005, TASK-007, TASK-057, TASK-058, TASK-069 |
| TASK-060 | TASK-003 |
| TASK-061 | TASK-009, TASK-057, TASK-060, TASK-078 |
| TASK-062 | TASK-060, TASK-078 |
| TASK-063 | TASK-009, TASK-024, TASK-062, TASK-064, TASK-069, TASK-078 |
| TASK-064 | TASK-029, TASK-031, TASK-043, TASK-050 |
| TASK-065 | TASK-009, TASK-016, TASK-024, TASK-076, TASK-078 |
| TASK-066 | TASK-017, TASK-041, TASK-078 |
| TASK-067 | TASK-006, TASK-009, TASK-016, TASK-024, TASK-076, TASK-078 |
| TASK-068 | TASK-075, TASK-078 |
| TASK-069 | TASK-002, TASK-004, TASK-005 |
| TASK-070 | TASK-006, TASK-069 |
| TASK-071 | TASK-007, TASK-040, TASK-054 |
| TASK-072 | TASK-007, TASK-054 |
| TASK-073 | TASK-007, TASK-051, TASK-054 |
| TASK-074 | TASK-060, TASK-062 |
| TASK-075 | TASK-037, TASK-059, TASK-070, TASK-071, TASK-072, TASK-073, TASK-074, TASK-077 |
| TASK-076 | TASK-006, TASK-016, TASK-029, TASK-031, TASK-037, TASK-038, TASK-064, TASK-073 |
| TASK-077 | TASK-003, TASK-007, TASK-029, TASK-045, TASK-049, TASK-053, TASK-054 |
| TASK-078 | TASK-019, TASK-030, TASK-046, TASK-059, TASK-060, TASK-070, TASK-076, TASK-077 |

## Топологические уровни
Внутри одного уровня задачи можно выполнять независимо, если их предшественники завершены. Уровни не являются спринтами.
| Уровень | Карточки |
|---|---|
| 1 | TASK-001 |
| 2 | TASK-002, TASK-004, TASK-008, TASK-044 |
| 3 | TASK-003, TASK-054 |
| 4 | TASK-032, TASK-052, TASK-060 |
| 5 | TASK-053 |
| 6 | TASK-045 |
| 7 | TASK-005 |
| 8 | TASK-013, TASK-069 |
| 9 | TASK-006, TASK-007, TASK-018, TASK-020, TASK-047, TASK-055 |
| 10 | TASK-010, TASK-021, TASK-039, TASK-070, TASK-072 |
| 11 | TASK-009, TASK-011, TASK-022, TASK-033, TASK-035 |
| 12 | TASK-012, TASK-036 |
| 13 | TASK-015 |
| 14 | TASK-014 |
| 15 | TASK-017, TASK-023 |
| 16 | TASK-024, TASK-025 |
| 17 | TASK-026, TASK-028, TASK-034 |
| 18 | TASK-027, TASK-029, TASK-030, TASK-037, TASK-038 |
| 19 | TASK-016, TASK-031, TASK-046 |
| 20 | TASK-019, TASK-040, TASK-048, TASK-050, TASK-056, TASK-058 |
| 21 | TASK-049, TASK-051, TASK-057, TASK-071 |
| 22 | TASK-041, TASK-059, TASK-073, TASK-077 |
| 23 | TASK-042 |
| 24 | TASK-043 |
| 25 | TASK-064 |
| 26 | TASK-076 |
| 27 | TASK-078 |
| 28 | TASK-061, TASK-062, TASK-065, TASK-066, TASK-067 |
| 29 | TASK-063, TASK-074 |
| 30 | TASK-075 |
| 31 | TASK-068 |

## Диаграммы функциональных частей

На каждой схеме сплошные рамки обозначают задачи данной части, пунктирные — входящие внешние задачи. Включены все прямые связи, входящие в задачи части; исходящие связи к другим частям находятся на схемах получателей.

- [Ч-01 — Основа проекта](module-graphs/part-01.svg)
- [Ч-02 — Учётные записи и полномочия](module-graphs/part-02.svg)
- [Ч-03 — Каталог и расписание](module-graphs/part-03.svg)
- [Ч-04 — Управление бронированиями](module-graphs/part-04.svg)
- [Ч-05 — Платежи и возвраты](module-graphs/part-05.svg)
- [Ч-06 — Абонементы](module-graphs/part-06.svg)
- [Ч-07 — Доступ в помещение](module-graphs/part-07.svg)
- [Ч-08 — Уведомления и фоновые задания](module-graphs/part-08.svg)
- [Ч-09 — Внешний календарь](module-graphs/part-09.svg)
- [Ч-10 — Отзывы и модерация](module-graphs/part-10.svg)
- [Ч-11 — Поддержка и аудит](module-graphs/part-11.svg)
- [Ч-12 — Отчётность](module-graphs/part-12.svg)
- [Ч-13 — Эксплуатация и защита данных](module-graphs/part-13.svg)
- [Ч-14 — Приёмка](module-graphs/part-14.svg)

## Наиболее длинная цепочка

Один из наиболее длинных путей содержит 31 задач: TASK-001 → TASK-004 → TASK-054 → TASK-052 → TASK-053 → TASK-045 → TASK-005 → TASK-013 → TASK-020 → TASK-010 → TASK-011 → TASK-012 → TASK-015 → TASK-014 → TASK-023 → TASK-024 → TASK-026 → TASK-027 → TASK-016 → TASK-040 → TASK-071 → TASK-041 → TASK-042 → TASK-043 → TASK-064 → TASK-076 → TASK-078 → TASK-062 → TASK-074 → TASK-075 → TASK-068. Указано число задач, а не время выполнения. Без оценки трудоёмкости календарный срок определить нельзя.
