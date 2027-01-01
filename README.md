<p align="right"><a href="https://github.com/rshagiev/cascade/tree/v0.1.2">Исходный код</a> · <a href="BUILDING.md">Сборка</a> · <a href="README.en.md">English</a></p>
<p align="center">
  <img src="media/impulse.png" width="148" height="148" alt="Знак Cascade — Импульс">
</p>
<h1 align="center">Cascade</h1>
<p align="center"><em>«Там, где раньше волки срали, мы проложим магистрали.»</em></p>
<p align="center"><strong>VPN для всего дома. Одно подключение. Все устройства.</strong></p>
<p align="center">
  Нативное приложение на <a href="https://blood-lang.org/">Blood</a> для WireGuard и AmneziaWG на Keenetic и Netcraze.<br>
  Выберите, что пойдёт через VPN, а что останется на прямом соединении.
</p>
<p align="center">
  <strong>Скачать · 0.1.2 BETA</strong><br>
  <a href="https://github.com/rshagiev/cascade/releases/download/v0.1.2/Cascade-Windows-x64.exe"><strong>Windows x64</strong></a>
  &nbsp; · &nbsp;
  <a href="https://github.com/rshagiev/cascade/releases/download/v0.1.2/Cascade-macOS-arm64.dmg"><strong>macOS · Apple Silicon</strong></a>
  &nbsp; · &nbsp;
  <strong>Linux</strong> <a href="https://github.com/rshagiev/cascade/releases/download/v0.1.2/Cascade-Linux-x64.run">x64</a> / <a href="https://github.com/rshagiev/cascade/releases/download/v0.1.2/Cascade-Linux-arm64.run">ARM64</a>
</p>
<p align="center"><a href="https://github.com/rshagiev/cascade/releases/download/v0.1.2/Cascade-Demo-Windows-x64.exe">Попробовать без роутера · Windows Demo</a></p>

![В Cascade выбраны Telegram, ChatGPT и Discord. На глобусе видны пути через VPN и напрямую](media/services.png)

<p align="center"><sub>Выбор сервисов · демонстрация Cascade</sub></p>

## Telegram через VPN, остальное напрямую

Отметьте Telegram в списке. Cascade сопоставит его адреса с маршрутами на роутере и покажет, какие сети можно добавить. Если часть адресов уже занята другими правилами, вы увидите доступный охват до записи.

<p align="center">
  <img src="media/wireguard.png" width="49%" alt="Демонстрация установки WireGuard после проверки резервной копии">
  <img src="media/tunnel.png" width="49%" alt="Демонстрация настройки VPN и проверки соединения">
</p>
<p align="center"><sub>Демонстрация · подготовка WireGuard и настройка подключения</sub></p>

Уже установленный WireGuard Cascade пропустит. Если потребуется перезапуск, предупредит заранее. Для готового подключения можно добавить сервисы, заменить профиль или проверить DNS и маршруты.

## Скачать

- **[Windows x64](https://github.com/rshagiev/cascade/releases/download/v0.1.2/Cascade-Windows-x64.exe)** — откройте EXE. Cascade установится для вашего пользователя и запустится. В следующий раз откройте его из меню «Пуск».
- **[macOS · Apple Silicon](https://github.com/rshagiev/cascade/releases/download/v0.1.2/Cascade-macOS-arm64.dmg)** — откройте DMG, перетащите Cascade в Applications и запустите оттуда.
- **Linux · [x64](https://github.com/rshagiev/cascade/releases/download/v0.1.2/Cascade-Linux-x64.run) / [ARM64](https://github.com/rshagiev/cascade/releases/download/v0.1.2/Cascade-Linux-arm64.run)** — откройте терминал в папке загрузки и выполните `sh Cascade-Linux-x64.run` или `sh Cascade-Linux-arm64.run`. Запускайте без sudo. После установки Cascade появится в меню приложений.

**[Windows Demo](https://github.com/rshagiev/cascade/releases/download/v0.1.2/Cascade-Demo-Windows-x64.exe)** открывается одним файлом без установки.

**Уже пользуетесь 0.1.0 или 0.1.1?** В официальной сборке нажмите **«Обновить»** вверху окна. Эта кнопка обновляет Cascade на компьютере. Прошивка роутера обновляется отдельно.

## Первое подключение

1. Подключитесь к домашней сети и нажмите **«Найти роутер»**.
2. Войдите с правами администратора. Для нового подключения выберите файл `.conf`.
3. Отметьте сервисы или выберите весь интернет. Нажмите **«Настроить VPN»** и дождитесь проверки связи.

Сначала сохраните резервную копию настроек роутера. Вход по локальному IP использует HTTP, поэтому работайте только в доверенной сети. В режиме «Весь интернет» при обрыве VPN доступ в интернет для этой сети остановится.

## Если VPN уже настроен

Откройте **«Добавить маршруты»**, отметьте Telegram и нажмите **«Добавить»**. После подтверждения сохранения можно сразу выбрать следующий сервис. Серые галочки показывают настроенные сервисы, красные — новый выбор. Если подходящих туннелей несколько, сначала выберите нужный.

Для нового файла подключения выберите **«Заменить профиль»**. В **«Оптимизировать VPN»** проверьте предложения по DNS и маршрутам. Применяются только отмеченные изменения. Объединять можно подходящие маршруты, которые Cascade добавил и проверил в текущем сеансе. Старые правила остаются на месте.

## Частые вопросы

**Как направить через VPN только отдельные сервисы?**  
Выберите режим «Только выбранные сервисы» и отметьте нужные. Правила работают по IP-адресам. Если один адрес используют несколько сервисов, маршрут будет общим.

**Нужна ли подписка?**  
Cascade не предоставляет VPN. Для нового подключения нужен совместимый файл `.conf` от провайдера или с вашего сервера. Если VPN уже работает на роутере, добавлять сервисы можно без нового профиля.

**Можно выключить компьютер после настройки?**  
Да. VPN-соединение поддерживает сам роутер.

**Что можно попробовать без Keenetic или Netcraze?**  
В Windows Demo можно пройти настройку на примере. Демо не подключается к сети и ничего не меняет на роутере.

## О бета-версии

Интерфейс Cascade и демо на русском языке. [Исходный код Cascade](https://github.com/rshagiev/cascade/tree/v0.1.2) открыт под [лицензией MIT](LICENSE). Для сторонних компонентов, данных и изображений действуют [их собственные условия](NOTICE.md). Уведомления также доступны в папке `assets` внутри сборок.

В 0.1.2 уменьшили размер загрузки и доработали движение от глобуса к роутеру и обратно. У Cascade появился [пульт для агентов](docs/AGENT.md). Команда `Cascade --agent services Telegram` найдёт сервис в каталоге без подключения к роутеру.

На изолированной копии для Mac с Apple Silicon проверили переход с 0.1.1 на 0.1.2, перезапуск и сохранность тестовых настроек. При разработке на Keenetic проверили добавление маршрутов, замену профиля и проверку связи. Новые проверки восстановления после прошивки прошли на имитаторе.

Пакеты Windows и Linux проверили без запуска 0.1.2 на этих системах. На macOS используется подпись ad hoc без нотариализации, на Windows нет подписи Authenticode. Не отключайте защиту системы. Официальное приложение проверяет подпись манифеста и контрольную сумму обновления. В Windows Demo обновлятора нет.

[Результаты проверок](docs/RELEASE-0.1.2.md) · [Документация проекта](docs/README.md)

[Что вошло в выпуск и контрольные суммы](https://github.com/rshagiev/cascade/releases/tag/v0.1.2) · [Сообщить об ошибке](https://github.com/rshagiev/cascade/issues)

Вопросы видны всем. Укажите версию Cascade, систему и шаг, на котором возникла проблема. Не прикладывайте пароли, ключи, адреса, файлы конфигурации и резервные копии.

<details>
<summary>Архивы для ручной установки и проверка файлов</summary>

[ZIP для Windows](https://github.com/rshagiev/cascade/releases/download/v0.1.2/Cascade-Windows-x64.zip) · [ZIP для Mac](https://github.com/rshagiev/cascade/releases/download/v0.1.2/Cascade-macOS-arm64.zip) · [Linux x64](https://github.com/rshagiev/cascade/releases/download/v0.1.2/Cascade-Linux-x64.tar.gz) · [Linux ARM64](https://github.com/rshagiev/cascade/releases/download/v0.1.2/Cascade-Linux-arm64.tar.gz) · [ZIP демо](https://github.com/rshagiev/cascade/releases/download/v0.1.2/Cascade-Demo-Windows-x64.zip)

Распакуйте архив целиком. Сохраните имена папок и файлы рядом с приложением. Для обычной установки достаточно одной ссылки вверху страницы.

[Суммы установщиков](https://github.com/rshagiev/cascade/releases/download/v0.1.2/INSTALLER-SHA256SUMS) · [Подпись Ed25519](https://github.com/rshagiev/cascade/releases/download/v0.1.2/INSTALLER-SHA256SUMS.sig) · [Суммы архивов](https://github.com/rshagiev/cascade/releases/download/v0.1.2/SHA256SUMS) · [Манифест обновлений](https://github.com/rshagiev/cascade/releases/download/v0.1.2/Cascade-stable.json)

Установщики Windows собраны с помощью [NSIS 3.13](https://nsis.sourceforge.io/Download). [Исходники NSIS и модуля LZMA](https://sourceforge.net/projects/nsis/files/NSIS%203/3.13/).

</details>
