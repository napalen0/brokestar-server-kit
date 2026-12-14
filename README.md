# Brokestar Server Kit

Host a Brokestar multiplayer server on Windows or Linux x64. Write game modes in Lua 5.4, JavaScript (QuickJS) or WebAssembly. The host needs neither a graphics card nor game files.

**[Download the server](https://github.com/napalen0/brokestar-server-kit/releases/latest)** · [Keymaster](https://redsuns.ru/dev/) · [Hosting guide](https://redsuns.ru/brokestar/wiki/hosting/) · [Lua API](docs/scripting.md)

## Start a server

1. Download the Windows `.zip` or Linux `.tar.gz` release asset and extract it to a new directory. GitHub's automatic source archives contain the documentation and examples only.
2. Register your server in [Keymaster](https://redsuns.ru/dev/). Edit the extracted `server.cfg`: set `name`, paste the issued key into `server_key`, and keep that file private. The [example configuration](server.cfg.example) shows the available settings.
3. Allow inbound TCP and UDP on the game port (default `7788`) and outbound HTTPS to Keymaster. If hosting from home, forward both protocols to the host.
4. Start the server using the commands below. In [Brokestar Launcher 1.7.6](https://github.com/napalen0/brokestar-launcher/releases/tag/v1.7.6), use **Direct connect** with `host:port`, for example `127.0.0.1:7788` on the same PC.

| Platform | Check configuration and scripts | Start |
| --- | --- | --- |
| Windows (PowerShell) | `.\brokestar-server.exe --config server.cfg --check` | `.\start.cmd` |
| Linux | `./brokestar-server --config server.cfg --check` | `./start.sh` |

The configuration check does not contact Keymaster. The server validates the key at startup. In the console, use `resources` to see which scripts loaded and `perf` to [check server load](docs/performance.md).

## Create a game mode

Start with the [welcome resource](resources/welcome/server/main.lua). It greets players and answers `/online` in the language selected in their launcher. See [player.lang](docs/scripting.md#player-language-server-012) for the language codes and a fallback example.

Create a directory under `resources/`, add a [resource manifest](resources/welcome/resource.toml) and a Lua script, then list your resource in `server.cfg`. Restart the server to load it. The [developer guide](https://redsuns.ru/brokestar/wiki/api/) covers events, shared state and map blips.

## Updates

The launcher updates players' clients. Server administrators install the [server release](https://github.com/napalen0/brokestar-server-kit/releases/latest) separately. Back up your configuration, resources and data before replacing the executable. See the [upgrade and systemd guide](docs/deploy.md).

Server 0.1.5 uses protocol 21. Use [Launcher 1.7.6](https://github.com/napalen0/brokestar-launcher/releases/tag/v1.7.6) and keep the server identity and resource database when upgrading. Remove the old `character` and `pitwall` examples from your resource list. Review any existing death and respawn settings: upgrading the executable does not edit your configuration.

The [resource SDK](docs/sdk21/README.md) provides HTML panels and SQLite or PostgreSQL storage. [Build your own appearance selector](docs/sdk21/appearance.md) with `players.set_appearance`, `players.get_appearance` and `players.appearance_limits`. Your resources decide when to show it, what to allow and whether to save changes. [Damage, timed recovery, respawn destinations and map icons](docs/sdk21/lives.md) are separate options, all off by default.
