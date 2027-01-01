<p align="center"><img src="assets/cascade-icon.png" width="116" alt="Cascade"></p>
<h1 align="center">Cascade · исходный код</h1>
<p align="center"><strong>VPN для всего дома. Одно подключение. Все устройства.</strong></p>
<p align="center"><a href="https://github.com/rshagiev/cascade#readme">Скачать Cascade или попробовать Windows Demo</a> · <a href="LICENSE">MIT</a> · <a href="NOTICE.md">Компоненты и данные</a></p>

Cascade настраивает WireGuard или AmneziaWG на роутере Keenetic или Netcraze. Можно выбрать отдельные сервисы, добавить маршруты или заменить профиль. После настройки VPN работает на самом роутере.

Для **Cascade 0.1.2 BETA** используйте [тег v0.1.2](https://github.com/rshagiev/cascade/tree/v0.1.2). Ветка main содержит также обновлённую документацию. Компактная сборка из исходников работает без автообновления. В [четырёх рабочих пакетах выпуска](https://github.com/rshagiev/cascade/releases/tag/v0.1.2) есть подписанный канал обновлений. Windows Demo запускается отдельно и не использует сеть.

## Собрать на Mac с Apple Silicon

Нужны [Blood](https://blood-lang.org/) **0.0.25**, его пакеты из `package.lock`, Xcode Command Line Tools и Bash. Если Blood установлен в другом месте, задайте `BLOOD` как полный путь к компилятору. Используйте новую папку вывода.

```sh
git clone --branch v0.1.2 https://github.com/rshagiev/cascade.git
cd cascade
mkdir -p build
bash scripts/build-compact.sh build/local
open build/local/Cascade.app --args --preview-welcome
```

Первый запуск в этом примере открывает автономный просмотр. Для рабочего режима закройте предпросмотр и запустите `Cascade.app` без аргументов. Для локальной сборки не нужны Go, учётная запись GitHub и ключи выпуска. Подпись macOS локальная, без нотариализации.

Локальный скрипт копирует [шаблон Info.plist](packaging/macos/Info.plist) с версией 0.0.1 и номером сборки 2. Поэтому Finder может показать 0.0.1 и для локальной сборки из тега v0.1.2. При упаковке официального приложения [сборщик](app-update/assemble.py) записывает 0.1.2 в оба поля. Для проверки обновления используйте установленный официальный пакет.

Перед работой с настоящим роутером сохраните резервную копию. Вход по локальному IP использует HTTP. Работайте в доверенной сети. Изменение маршрутов может прервать доступ в интернет.

## Проверить без роутера

Из корня проекта с Blood в PATH и Python 3 для локальных HTTP-стендов выполните следующие команды. Стенды RCI и замены вызывают `~/.blood/bin/blood` напрямую. Для последней команды сначала соберите приложение по инструкции выше.

```sh
export PATH="$HOME/.blood/bin:$PATH"
mkdir -p build
blood --db "$PWD/build/check-db" check
blood --db "$PWD/build/check-db" test --timeout 150
python3 scripts/test-fold-loopback.py
python3 scripts/test-rci-loopback.py
python3 scripts/test-swap-rci.py
python3 scripts/test-route-stress.py
CASCADE_OFFSCREEN_SMOKE=1 "$PWD/build/local/Cascade.app/Contents/MacOS/Cascade" --preview-welcome
```

На macOS ARM64 проверены сборка, автономный запуск без окна, тесты Blood и локальная имитация HTTP API. В проверку не входит запись на физический роутер. Сборки Windows и Linux не запускались на целевых системах. Это проверка сборки из исходников, побайтовое совпадение исполняемых файлов с релизом не заявляется.

## Ресурсы выпуска 0.1.2

Обычная локальная сборка выше оставляет прежнюю упаковку без потерь. Для официальных пакетов используйте исходные файлы из этого тега. Нужны Python 3 с NumPy и clang. В новой папке сборки выполните команды ниже.

```sh
python3 scripts/pack-frm3.py build/locked
bash scripts/stage-frm3.sh "$PWD/build/locked" "$PWD/build/art"
bash scripts/check-art.sh "$PWD/build/art"
```

Передайте `$PWD/build/art` как каталог ресурсов сборщику с обновлятором или упаковщику демо. Упаковщик сверяет все девять производных файлов с [эталоном](packaging/frm3.sha256). Для проверки пикселей используйте `cascade.frmcheck.main` из [инструкции тестовой сборки](docs/FRM3-MAC.md). Официальное приложение запускается через `cascade.main`.

## Упаковка

[Обычный вход](src/app/cascade.blood) — `cascade.main`, [демо](src/app/demo-entry.blood) — `cascade.demo.main`. Для рабочего пакета с обновлениями следуйте [инструкции интеграции](app-update/README.md). При кросс-компоновке используйте [отдельный каталог IR](scripts/link-compact.sh) для каждой цели. Демо собирается из исходного дерева без интеграции обновлятора и упаковывается [своим скриптом](scripts/package-demo.sh).

[Скрипт установщиков](packaging/installers/package.sh) запускается на Mac с NSIS и 7-Zip. Первый аргумент — каталог четырёх рабочих архивов, ZIP демо и проверенного SHA256SUMS. Если в списке есть манифест, он должен лежать рядом. Второй аргумент — новая папка для DMG, двух EXE, двух RUN и INSTALLER-SHA256SUMS. Подпись списка сумм выпускается отдельно. Перепаковка не требует изменения исходных архивов.

## Где что лежит

[Документация проекта](docs/README.md) · [Философия](docs/PRODUCT-PHILOSOPHY.md) · [Проверка выпуска](docs/REPOSITORY-ACCEPTANCE.md)

- [Состояние и переходы](src/app/cascade.blood), [сессия роутера](src/router/session.blood), [вход](src/router/rci-login.blood).
- [Выбор маршрутов](src/flows/routes/route-resolution.blood), [память сервисов](src/flows/routes/route-memory.blood), [объединение подтверждённых сетей](src/core/compact.blood).
- [Упаковка кадров](src/app/pack-frames.blood), [ресурсы приложения](assets/), [сборка](scripts/build-compact.sh).
- [Отдельный модуль обновления и сборка с Go](app-update/README.md). [Установщики](packaging/installers/package.sh) используют уже подготовленные пакеты.

## English

Build from [tag v0.1.2](https://github.com/rshagiev/cascade/tree/v0.1.2).

Cascade is a native VPN setup app for Keenetic and Netcraze routers. [Download the beta](README.en.md) or build on Apple Silicon with Blood 0.0.25 and Xcode Command Line Tools using the commands above. The app UI is in Russian. The preview runs offline. Local builds omit the optional Go updater. Original Cascade code is available under the [MIT license](LICENSE). See [notices](NOTICE.md) for third-party materials.
