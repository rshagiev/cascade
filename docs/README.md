# Как устроен Cascade

[Философия продукта](PRODUCT-PHILOSOPHY.md) · [Карта экранов](SCREEN-GUIDE.md) · [Визуальный язык](DESIGN-LANGUAGE.md)

Чтобы проследить одно действие, начните с выбора сервиса в [приложении](../src/app/cascade.blood). Посмотрите, как [план](../src/flows/routes/route-review.blood) учитывает уже настроенные сети, как [исполнитель](../src/router/rci-routes.blood) проверяет результат и как [память сервисов](../src/flows/routes/route-memory.blood) связывает его с устройством.

| Каталог | Назначение |
|---|---|
| [app](../src/app/) | Точки входа, состояние приложения и обработка событий |
| [core](../src/core/) | Факты, готовность, планирование и аудит |
| [router](../src/router/) | Обнаружение, вход и обмен с роутером |
| [flows](../src/flows/) | Настройка, замена профиля, маршруты и восстановление |
| [ui](../src/ui/) | Нативные экраны и движение |
| [tests](../src/tests/) | Наборы проверок в дополнение к тестам рядом с кодом |

[Ядро](ROUTER-CORE.md) · [Вход](ROUTER-LOGIN.md) · [Протокол RCI](BOOTSTRAP-API.md) · [Сборка](../BUILDING.md) · [Автообновление](../app-update/README.md)

Для изменений используйте [правила проекта](../AGENTS.md), [проектный навык](../.agents/skills/product-first-engineering/SKILL.md) и [проверки выпуска](REPOSITORY-ACCEPTANCE.md).
