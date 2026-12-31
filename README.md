# Cascade Router · BETA

Настройте WireGuard или AmneziaWG на Keenetic или Netcraze. Выберите сервисы, которые должны работать через VPN. После настройки Cascade можно закрыть.

**Впервые здесь?** На Windows можно [попробовать демо без роутера](https://github.com/rshagiev/cascade-router-releases/releases/latest/download/Cascade-Demo-Windows-x64.zip). Оно показывает весь путь на примере и не меняет сеть.

## Скачать

| Система | Архив | Что открыть после распаковки |
| --- | --- | --- |
| macOS · Apple Silicon | [ZIP](https://github.com/rshagiev/cascade-router-releases/releases/latest/download/Cascade-macOS-arm64.zip) | `Cascade.app` |
| Windows · x64 | [ZIP](https://github.com/rshagiev/cascade-router-releases/releases/latest/download/Cascade-Windows-x64.zip) | `Cascade/Cascade.exe` |
| Linux · x64 | [tar.gz](https://github.com/rshagiev/cascade-router-releases/releases/latest/download/Cascade-Linux-x64.tar.gz) | В каталоге Cascade запустите `./Cascade` |
| Linux · ARM64 | [tar.gz](https://github.com/rshagiev/cascade-router-releases/releases/latest/download/Cascade-Linux-arm64.tar.gz) | В каталоге Cascade запустите `./Cascade` |

Распакуйте архив целиком в доступную для записи папку. Сохраните исходные имена и файлы рядом с приложением. В демо откройте `Cascade-Demo/Cascade-Demo.exe`. [Версия, ограничения и контрольные суммы](https://github.com/rshagiev/cascade-router-releases/releases/latest).

## Перед подключением

Для первого подключения подготовьте файл `.conf` от своего VPN-провайдера и доступ администратора роутера. Работайте в доверенной домашней сети. Вход по локальному IP использует HTTP. Сохраните резервную копию настроек роутера. Рабочее приложение может менять маршруты и прерывать доступ в интернет.

Найдите роутер, войдите и выберите профиль и сервисы. В режиме «Весь интернет» при обрыве VPN доступ для выбранной сети остановится. Старые правила автоматически не объединяются.

## Статус беты

Проверяли автономный интерфейс на Mac и операции на симуляторе. На физическом роутере этот выпуск не проверяли. Сборки Windows и Linux пока не запускали на целевых системах. macOS использует локальную подпись ad hoc без нотариализации, Windows без Authenticode. Система может заблокировать запуск. Не отключайте защиту.

Обычная версия проверяет наличие обновления при запуске. Когда доступен новый подписанный выпуск, в шапке появляется «Обновить». Демо не обновляется. Этот репозиторий содержит только выпуски и описание. Для установки выбирайте архив вашей системы в разделе Releases.

В [сообщении об ошибке](https://github.com/rshagiev/cascade-router-releases/issues) укажите версию Cascade, систему и шаг, на котором возникла проблема. Обсуждение публичное. Не прикладывайте пароли, ключи, конфигурации, адреса или резервные копии.
