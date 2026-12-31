<p align="center"><img src="assets/cascade-icon.png" width="116" alt="Cascade"></p>
<h1 align="center">Cascade · исходный код</h1>
<p align="center"><strong>VPN для всего дома. Одно подключение. Все устройства.</strong></p>
<p align="center"><a href="https://github.com/rshagiev/cascade-router-releases#readme">Скачать Cascade или попробовать Windows Demo</a> · <a href="LICENSE">MIT</a> · <a href="NOTICE.md">Компоненты и данные</a></p>

Cascade настраивает WireGuard или AmneziaWG на роутере Keenetic или Netcraze. Можно выбрать отдельные сервисы, добавить маршруты или заменить профиль. После настройки VPN работает на самом роутере.

Это снимок кода линии **0.1.0 BETA**. Интерфейс на русском языке. В этом дереве убраны пути к рабочей папке разработчика и заменён адрес в синтетических тестах. В локальную сборку включены уведомления о сторонних компонентах. Сборка из кода по умолчанию не получает обновления. Официальные пакеты выходят на [странице загрузок](https://github.com/rshagiev/cascade-router-releases/releases/latest).

Для сборки используйте [снимок source-v0.1.0](https://github.com/rshagiev/cascade-router-releases/tree/source-v0.1.0). В автоматических архивах GitHub «Source code» у релиза v0.1.0 сохранилась только документация.

## Собрать на Mac с Apple Silicon

Нужны [Blood](https://blood-lang.org/) **0.0.25**, его пакеты из `package.lock`, Xcode Command Line Tools и Bash. Если Blood установлен в другом месте, задайте `BLOOD` как полный путь к компилятору. Используйте новую папку вывода.

```sh
git clone --branch source-v0.1.0 https://github.com/rshagiev/cascade-router-releases.git
cd cascade-router-releases
mkdir -p build
bash scripts/build-compact.sh build/local
open build/local/Cascade.app --args --preview-welcome
```

Первый запуск в этом примере открывает автономный просмотр. Для рабочего режима запустите `Cascade.app` без аргументов. Для локальной сборки не нужны Go, учётная запись GitHub и ключи выпуска. Подпись macOS локальная, без нотариализации.

Перед работой с настоящим роутером сохраните резервную копию. Вход по локальному IP использует HTTP. Работайте в доверенной сети. Изменение маршрутов может прервать доступ в интернет.

## Проверить без роутера

Из корня проекта с Blood в PATH и Python 3 для локальных HTTP-стендов выполните следующие команды. Второй HTTP-тест использует стандартную установку Blood в `~/.blood/bin`.

```sh
export PATH="$HOME/.blood/bin:$PATH"
mkdir -p build
blood --db "$PWD/build/check-db" check
blood --db "$PWD/build/check-db" test --timeout 120
python3 scripts/test-fold-loopback.py
python3 scripts/test-rci-loopback.py
CASCADE_OFFSCREEN_SMOKE=1 "$PWD/build/local/Cascade.app/Contents/MacOS/Cascade" --preview-welcome
```

На macOS ARM64 проверены сборка, автономный запуск без окна, тесты Blood и локальная имитация HTTP API. В проверку не входит запись на физический роутер. Сборки Windows и Linux не запускались на целевых системах. Это проверка сборки из исходников, побайтовое совпадение исполняемых файлов с релизом не заявляется.

## Где что лежит

- [Состояние и переходы](cascade.blood), [сессия роутера](session.blood), [вход](rci-login.blood).
- [Выбор маршрутов](route-resolution.blood), [память сервисов](route-memory.blood), [объединение подтверждённых сетей](compact.blood).
- [Упаковка кадров](pack-frames.blood), [ресурсы приложения](assets/), [сборка](scripts/build-compact.sh).
- [Отдельный модуль обновления и сборка с Go](app-update/README.md). [Установщики](packaging/installers/package.sh) используют уже подготовленные пакеты.

## English

Use the [source-v0.1.0 snapshot](https://github.com/rshagiev/cascade-router-releases/tree/source-v0.1.0) for builds. The automatic GitHub source archives attached to v0.1.0 contain only the original documentation.

Cascade is a native VPN setup app for Keenetic and Netcraze routers. [Download the beta](README.en.md) or build on Apple Silicon with Blood 0.0.25 and Xcode Command Line Tools using the commands above. The app UI is in Russian. The preview runs offline. Local builds omit the optional Go updater. Original Cascade code is available under the [MIT license](LICENSE). See [notices](NOTICE.md) for third-party materials.
