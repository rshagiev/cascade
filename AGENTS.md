# Cascade Router — project principles

## Делать сложное просто

Перед правкой прочитай [принципы Cascade](docs/PRODUCT-PHILOSOPHY.md).

- Сначала сформулируй, что человек сможет сделать после изменения и как это проверить из обычного Cascade. Пройди существующий путь до места, где он мешает.
- Всё, что можно достоверно определить, выясни внутри приложения. Пропускай уже выполненное. Если выбор меняет чужой трафик или действующее подключение, покажи последствия и дай выбрать.
- Сохраняй контекст при возврате. Связывай движение и подписи с одной операцией. Показывай успех только после проверки результата. При обрыве сначала выясни, что успело измениться.
- Рабочие детали в пределах поручения решай и проверяй самостоятельно. Своди выводы исполнителей сам. Владельцу проекта выноси конкретную развилку с последствиями и рекомендацией, когда без него решение принять нельзя.
- Самостоятельность не даёт разрешения менять реальную сеть, публиковать, тратить деньги или раскрывать секреты. Сохраняй границы выданного разрешения.

## Работа в репозитории

- Используй [проектный навык](.agents/skills/product-first-engineering/SKILL.md), [проверки выпуска](docs/REPOSITORY-ACCEPTANCE.md) и [инструкции сборки](BUILDING.md).
- Сохраняй структуру [src](docs/README.md). Файлы Blood должны иметь уникальные имена, поскольку упаковка собирает их в одном каталоге. В корне оставляй только манифест package.blood.
- Перед изменениями прочитай [контракт ядра](docs/ROUTER-CORE.md), [правила входа](docs/ROUTER-LOGIN.md) и [обмена с панелью](docs/BOOTSTRAP-API.md). Проверяй привязку устройства и сеанса перед каждым запросом. При смене устройства, неверном доказательстве или истечении сеанса остановись. Не ослабляй проверки подлинности.
- Работай с синтетическими данными. Не включай в репозиторий настройки роутера, профили, учётные данные, ключи подписи и журналы с личными данными. Доступ к устройству и публикация требуют отдельных разрешений.
- Для интерфейса сверяй [карту экранов](docs/SCREEN-GUIDE.md) и [визуальный язык](docs/DESIGN-LANGUAGE.md). Проверяй поведение и геометрию в нативном окне.
- Для сравнительной визуальной приёмки соблюдай [контракт A/B](docs/REPOSITORY-ACCEPTANCE.md#визуальная-приёмка-ab): одна база, одинаковый вход и фикстура, одинаковое состояние и маршрут. Не сравнивай `--preview-*` с полноценным демо. Подписывай окна и фиксируй версии, прежде чем передавать их владельцу.
- Опубликованные архивы и подписанные манифесты неизменяемы. Сохраняй совместимость с [каналом обновлений](app-update/README.md). Отдельно указывай, какие платформы собраны, на каких проверен запуск и какие сценарии прошли только на имитаторе.

## Technology
- Build a native desktop application for Linux, Windows and macOS. Blood is the primary language for the entire product, including UI, domain model, configuration planning, network orchestration and tests.
- Prefer Blood's standard library and first-party packages (`ui`, `ui.app`, `ui.desktop`, etc.). No Tauri, Electron, WebView, separate web frontend, or other language/runtime merely for convenience.
- Do not introduce third-party packages unless an actual missing capability warrants them. First check Blood's existing capabilities and native OS APIs. If an external dependency is genuinely needed (e.g. an audited cryptographic implementation), document why, isolate it behind a narrow interface, and keep it minimal. Do not reinvent cryptography.
- Treat experimental platform support as an engineering problem to test, not a reason to abandon Blood silently. Verify native builds and actual UI behavior on all three platforms; distinguish tested targets from assumptions.

## Product experience
- Native, clean, simple; no browser-like installer or technical terminology in the happy path. The complexity belongs in the application, not in the user's instructions.
- Aim for no more than three meaningful user steps: find and authorize the router, choose the connection/routing option, apply. Reuse safe defaults and detect prerequisites automatically. Show advanced settings only when necessary.
- The router remains the VPN client. Once configured, the application need not run in the background. Make changes understandable, verifiable and reversible; preserve the user's existing internet access and unrelated settings.
- A single source of truth for state and design primitives. Prefer composable architecture to per-screen exceptions and hard-coded patches.

## Cascade 0.1.2 BETA

- [Состояние выпуска](docs/RELEASE-0.1.2.md) и [проверки](docs/REPOSITORY-ACCEPTANCE.md) разделяют запуск на Mac, проверки пакетов и сценарии на имитаторе. Обновляй обе локализации публичной страницы вместе.
- Сверяй [манифест](package.blood), [обычный вход](src/app/cascade.blood) и [демо](src/app/demo-entry.blood). Не перемещай код, нужный рабочей сборке, в `src/tests`. После переноса файлов проверь чистую сборку и состав дерева с обновлятором.
- Проверяй второе добавление в том же сеансе, границу 32/33, сохранение и откат при отказе. Потеря ответа требует чтения состояния. После обновления прошивки проверяй DNS, трафик активных туннелей и выход компьютера, даже если панель уже доступна.
- У официальных сборок 0.1.2, 0.1.1 и 0.1.0 общий подписанный идентификатор `rshagiev/cascade-router-releases`. [Публичный проект](https://github.com/rshagiev/cascade) доступен через перенаправление старого адреса. Не занимай прежнее имя репозитория и не меняй идентификатор без проверенной миграции. Не меняй теги, архивы или манифесты опубликованных версий.
