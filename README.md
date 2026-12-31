<p align="center">
  <img src="media/impulse.png" width="148" height="148" alt="Знак Cascade — Импульс">
</p>
<h1 align="center">Cascade</h1>
<p align="center"><strong>VPN для всего дома. Одно подключение. Все устройства.</strong></p>
<p align="center">
  Настройте WireGuard или AmneziaWG на роутере Keenetic или Netcraze.<br>
  Выберите, что пойдёт через VPN, а что останется на прямом соединении.
</p>
<p align="center">
  <a href="https://github.com/rshagiev/cascade-router-releases/releases/latest"><strong>Скачать Cascade · 0.1.0 BETA</strong></a>
  &nbsp;&nbsp;·&nbsp;&nbsp;
  <a href="https://github.com/rshagiev/cascade-router-releases/releases/latest/download/Cascade-Demo-Windows-x64.zip"><strong>Попробовать без роутера · Windows Demo</strong></a>
</p>

![В Cascade выбраны Telegram, ChatGPT и Discord. На глобусе видны пути через VPN и напрямую](media/services.png)

<p align="center"><sub>Выбор сервисов · демонстрация Cascade</sub></p>

## Telegram через VPN, остальное напрямую

Отметьте Telegram в списке. Cascade сопоставит его адреса с маршрутами на роутере и покажет, какие сети можно добавить. Если часть адресов уже занята другими правилами, вы увидите доступный охват до записи.

Настройка действует на устройствах в домашней сети. После проверки можно закрыть Cascade и выключить компьютер. Соединение держит роутер.

<p align="center">
  <img src="media/wireguard.png" width="49%" alt="Демонстрация установки WireGuard после проверки резервной копии">
  <img src="media/tunnel.png" width="49%" alt="Демонстрация настройки VPN и проверки соединения">
</p>
<p align="center"><sub>Демонстрация · подготовка WireGuard и настройка подключения</sub></p>

Уже установленный WireGuard Cascade пропустит. Если потребуется перезапуск, предупредит заранее. Для готового подключения можно добавить сервисы, заменить профиль или проверить DNS и маршруты.

## Скачать

| Система | Загрузка | После распаковки |
| --- | --- | --- |
| macOS · Apple Silicon | [Cascade для Mac](https://github.com/rshagiev/cascade-router-releases/releases/latest/download/Cascade-macOS-arm64.zip) | Откройте `Cascade.app` |
| Windows · x64 | [Cascade для Windows](https://github.com/rshagiev/cascade-router-releases/releases/latest/download/Cascade-Windows-x64.zip) | Откройте `Cascade.exe` |
| Linux · x64 | [Cascade для Linux](https://github.com/rshagiev/cascade-router-releases/releases/latest/download/Cascade-Linux-x64.tar.gz) | В папке Cascade запустите `./Cascade` |
| Linux · ARM64 | [Cascade для Linux ARM64](https://github.com/rshagiev/cascade-router-releases/releases/latest/download/Cascade-Linux-arm64.tar.gz) | В папке Cascade запустите `./Cascade` |

**[Windows Demo](https://github.com/rshagiev/cascade-router-releases/releases/latest/download/Cascade-Demo-Windows-x64.zip)** работает без роутера и без доступа к сети. Распакуйте ZIP и откройте `Cascade-Demo.exe`. Все данные и действия в демо условные.

## Первое подключение

1. Распакуйте архив целиком в папку, куда можно записывать файлы. Подключитесь к домашней сети и нажмите **«Найти роутер»**.
2. Войдите с правами администратора. Для нового подключения выберите файл `.conf` от своего VPN-провайдера.
3. Отметьте сервисы или выберите весь интернет. Нажмите **«Настроить VPN»** и дождитесь проверки связи.

Сначала сохраните резервную копию настроек роутера. Вход по локальному IP использует HTTP, поэтому работайте только в доверенной сети. В режиме «Весь интернет» при обрыве VPN доступ в интернет для этой сети остановится.

## О бета-версии

Проверили автономный интерфейс на Mac и операции на симуляторе. Этот выпуск не испытывали на физическом роутере. Windows и Linux собраны без проверки запуска. На macOS используется подпись ad hoc без нотариализации, на Windows нет подписи Authenticode. Если система блокирует запуск, не отключайте защиту.

Когда появится новая версия, Cascade предложит обновление в окне приложения. Перед установкой он проверит подпись манифеста и контрольную сумму пакета. В демо обновлений нет.

[Что вошло в выпуск и контрольные суммы](https://github.com/rshagiev/cascade-router-releases/releases/latest) · [Сообщить об ошибке](https://github.com/rshagiev/cascade-router-releases/issues)

Вопросы видны всем. Укажите версию Cascade, систему и шаг, на котором возникла проблема. Не прикладывайте пароли, ключи, адреса, файлы конфигурации и резервные копии.
