# Brokestar Server Kit

Host a Brokestar multiplayer server on Windows or Linux x64. Write game modes in Lua 5.4, JavaScript (QuickJS) or WebAssembly. The host needs neither a graphics card nor game files.

**[Download the server](https://github.com/napalen0/brokestar-server-kit/releases/latest)** · [Keymaster](https://redsuns.ru/dev/) · [Hosting guide](https://redsuns.ru/brokestar/wiki/hosting/) · [Lua API](docs/scripting.md)

## Start a server

1. Download the Windows `.zip` or Linux `.tar.gz` release asset and extract it to a new directory. It starts an empty world: no game mode, jobs or shop. GitHub's automatic source archives contain the documentation, tools and examples only.
2. Register your server in [Keymaster](https://redsuns.ru/dev/). Edit the extracted `server.cfg`: set `name`, paste the issued key into `server_key`, and keep that file private. The [example configuration](server.cfg.example) shows the available settings.
3. Allow inbound TCP and UDP on the game port (`bind` in `server.cfg`; the supplied file listens on this PC only, `127.0.0.1:17794`) and outbound HTTPS to Keymaster. If hosting from home, forward both protocols to the host.
4. Start the server using the commands below. In [Brokestar Launcher 1.8.0](https://github.com/napalen0/brokestar-launcher/releases/tag/v1.8.0), use **Direct connect** with `host:port`, for example `127.0.0.1:17794` on the same PC.

| Platform | Check configuration and scripts | Start |
| --- | --- | --- |
| Windows (PowerShell) | `.\brokestar-server.exe --config server.cfg --check` | `.\start.cmd` |
| Linux | `./brokestar-server --config server.cfg --check` | `./start.sh` |

The configuration check does not contact Keymaster. The server validates the key at startup. In the console, use `resources` to see which scripts loaded and `perf` to [check server load](docs/performance.md).

## Create a game mode

Start with the [welcome resource](resources/welcome/server/main.lua): copy it from this repository into the server's `resources` folder. It greets players and answers `/online` in the language selected in their launcher. See [player.lang](docs/scripting.md#player-language-server-012) for the language codes and a fallback example.

Create a directory under `resources/`, add a [resource manifest](resources/welcome/resource.toml) and a Lua script, then list your resource in `server.cfg`. Restart the server to load it. The [developer guide](https://redsuns.ru/brokestar/wiki/api/) covers events, shared state and map blips.

## Updates

The launcher updates players' clients. Server administrators install the [server release](https://github.com/napalen0/brokestar-server-kit/releases/latest) separately. Back up your configuration, resources and data before replacing the executable. See the [upgrade and systemd guide](docs/deploy.md).

Server 0.1.6 uses protocol 22 and needs [Launcher 1.8.0](https://github.com/napalen0/brokestar-launcher/releases/tag/v1.8.0). Players on Launcher 1.7.x cannot join it, and Launcher 1.8.0 cannot join a 0.1.5 server. Keep the server identity and resource database when upgrading, and review your settings: replacing the executable does not edit your configuration.

## Community SDK

The SDK is in this repository and in `Brokestar-Community-SDK.zip` of the release:

- [Server API for Lua, JavaScript and WebAssembly](docs/sdk21/README.md), [events and scripts](docs/scripting.md), [SQL storage](docs/sdk21/sql.md), [workers](docs/sdk21/workers.md)
- [World and actions](docs/sdk21/world-api.md), [vehicles](docs/sdk21/vehicle-api.md), [scenes with shared NPCs and props](docs/sdk21/scenes.md), [voice](docs/sdk21/voice.md)
- [HTML interfaces](docs/sdk21/nui.md) and [how to build them](docs/sdk21/panel-build.md), [JavaScript types](types/README.md)
- [Maps](docs/sdk21/maps.md) with `tools/map-editor.html`, [cover checks](docs/sdk21/cover.md), [appearance](docs/sdk21/appearance.md), [death and respawn](docs/sdk21/lives.md)

The guides stay in `docs/sdk21`, the folder name of the first SDK. They describe the current server.
