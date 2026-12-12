# Brokestar Server Kit

Run a community server on Windows or Linux x64 and build a game mode with Lua 5.4. The server does not require game files or a graphics card.

**[Download for Windows or Linux](https://github.com/napalen0/brokestar-server-kit/releases/latest)** · [Keymaster](https://redsuns.ru/dev/) · [Hosting guide](https://redsuns.ru/brokestar/wiki/hosting/) · [Lua API](docs/scripting.md)

**Server 0.1.3 · Protocol 20.** The server reserves seats during entry and releases stale reservations. Players should also update through Brokestar Launcher to receive seat corrections and use the server's voice range. [Upgrade an existing server](docs/deploy.md#upgrading-to-013).

## Start a server

1. Download the ZIP for Windows or the tar.gz for Linux from **Releases** and extract it to a new directory. GitHub's automatic source archives contain documentation and examples only.
2. Sign in to Keymaster with Discord, register a server, and set `server_key` in your local `server.cfg`. Keep this credential private.
3. Choose a name and set the port. Allow TCP and UDP on that port (default: 7788).
4. Run `start.cmd` on Windows or `./start.sh` on Linux. Connect by address in [Brokestar Launcher](https://github.com/napalen0/brokestar-launcher/releases/latest).

The [welcome resource](resources/welcome/server/main.lua) greets each player and answers `/online` in their launcher language. Server 0.1.2 adds [player.lang](docs/scripting.md#player-language-server-012) to Lua. Create additional resources in your server's `resources/` folder and enable them in `server.cfg`.

## Быстрый старт

**Сервер 0.1.3 · Протокол 20.** Сервер закрепляет место за игроком на время посадки и освобождает его при потере связи. Чтобы клиент обрабатывал отказ в посадке и учитывал радиус голосового чата, игрокам нужно обновиться через Brokestar Launcher.

Скачайте архив для своей ОС из раздела [Releases](https://github.com/napalen0/brokestar-server-kit/releases/latest). Получите ключ в [Keymaster](https://redsuns.ru/dev/), укажите его в локальном `server.cfg` и запустите `start.cmd` или `./start.sh`. Для подключения используйте адрес сервера и порт в лаунчере.

Пример `welcome` приветствует игроков и отвечает на `/online` на языке их лаунчера. С версии 0.1.2 язык доступен в Lua через [player.lang](docs/scripting.md#player-language-server-012). Свой режим можно написать на Lua. [Инструкция по запуску](https://redsuns.ru/brokestar/wiki/hosting/) · [Справочник разработчика](https://redsuns.ru/brokestar/wiki/api/).
