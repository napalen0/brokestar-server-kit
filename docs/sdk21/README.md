# Brokestar server resources · Server Kit 0.1.5 · protocol 21

Use Launcher 1.7.6 with its client and agent for this protocol 21 server. Start with a dedicated test database and a loopback address. See [hosting and upgrades](../deploy.md) and [Lua scripting](../scripting.md).

| Guide | What to check |
| --- | --- |
| [Encrypted transport](transport.md) | Server identity, client trust and TCP/UDP configuration |
| [HTML panels](panels.md) | Write a client Lua menu and deliver one HTML file |
| [Appearance](appearance.md) | Build your own outfit selector, validate model limits and save a choice |
| [Remote players](actors.md) | Movement, grapples, recovery and passenger entry |
| [Player lives](lives.md) | Any death, with or without a knockdown timer, custom destinations and Lua events |
| [Vehicles](vehicles.md) | Steering, cornering, aircraft, collisions and diagnostic traces |
| [Trails and hit feedback](effects.md) | Cosmetic effects versus confirmed player damage |
| [Map cover](cover.md) | Static meshes, map volumes and approximate vehicle cover |

Only `welcome` starts in the supplied configuration. `life_log` and `sdk_lab` are optional examples. The panel and appearance guides contain code to adapt in your own resource; there is no bundled UI, room or preset game mode.

## Try the SDK

The kit includes `resources/sdk_lab`. Append `sdk_lab` to the comma-separated `resources` setting in `server.cfg`. Check the configuration with `brokestar-server --config server.cfg --check`, then start the server normally.

- Type **/sdk** twice in chat. Your private reply shows the number of invocations across this server. Restarting the server preserves the counter.
- Type **/sdk_wasm**. Only the player who ran it should receive “Brokestar SDK | WebAssembly OK”.
- Check the server console with `resources` for handler, command, timer and callback error counts. The memory figure is for the Lua state only.

## Entry points

```toml
name = "sdk_lab"
server = ["server/check.js", "server/check.wasm"]
```

Files in `server` run in order. You can mix Lua 5.4, JavaScript and WebAssembly. Keep server code and credentials out of `client` and `client_files`. JavaScript and WebAssembly here run **only on the server**. Client scripts are still Lua. Each resource has independent script state and storage. Restart the server to reload it.

## JavaScript

The server runs synchronous QuickJS scripts with a shared context per resource. No Node.js, npm resolution, browser globals, asynchronous event loop or filesystem APIs are provided. Register handlers during script loading:

```js
events.on("playerJoin", player => {
    players.tell(player.id, "Welcome " + player.name + "!");
});
commands.add("pingme", (player, args) => {
    const current = players.get(player.id);
    players.tell(player.id, "Ping: " + (current?.ping ?? "?"));
});
```

Use `events.on(name, fn)` for server events and `events.on_client(name, fn)` for messages from client Lua. Treat the latter's payload as untrusted. The first parameter of a client handler is the sending player. Event names, argument order and entity IDs match the server Lua API. Lua, JS and Wasm can exchange events using `events.emit`.

The following synchronous calls are shared by JS and Wasm:

| API | Functions |
| --- | --- |
| Global | `log`, `hash` |
| events | `emit`, `emit_client` |
| players | `get`, `all`, `tell`, `allowed`, `teleport`, `set_model`, `set_appearance`, `get_appearance`, `appearance_limits`, `set_dimension` |
| chat | `broadcast` |
| storage | `get`, `set`, `delete` |
| bags | `global`, `player`, `vehicle`, `set_global`, `set_player`, `set_vehicle` |
| world | `set_time`, `set_weather`, `set_rules` |
| vehicles | `create`, `get`, `destroy`, `all` |
| blips | `create`, `get`, `remove`, `set`, `all` |

Use JSON-compatible values: UTF-8 strings, finite numbers, booleans, arrays and string-keyed objects. A missing value is `null`. Use strings for exact IDs beyond the safe integer range of JS. Do not mix named keys with positional entries in Lua arrays sent to guests.

## WebAssembly

Use a standalone wasm32 module without WASI. For the sample, `check.wat` is the source and `check.wasm` is its ready-to-run binary. Rebuild with `wat2wasm check.wat -o check.wasm` (WABT). Export one linear memory named `memory` to use the imports below.

- Export a function with signature `() -> ()` named `on_playerJoin`, `command_example`, or `client_example` to handle a server event, the command `/example`, or a client event respectively. Change the part after the first underscore to select another event or command.
- Import `bs.args(out, capacity) -> length` to copy the callback argument array as UTF-8 JSON.
- Import `bs.call(ptr, length, out, capacity) -> length` to send UTF-8 JSON such as `["storage.get","calls"]`. The output is a JSON value, with no trailing NUL. Reserve 65536 bytes before invoking operations with side effects; a short buffer traps after the operation.
- Import `bs.reply(ptr, length) -> ()` inside a command to tell only its sender a UTF-8 message (up to 512 bytes).
- All lengths and offsets use i32. Out-of-bounds memory, unsupported imports and invalid requests trap.

Limits: eight JS/Wasm entries per resource, 2 MiB per file, 256 registered handlers per JS context or Wasm instance, 256 calls to the game API per callback, 64 KiB per JSON message, 32 arguments. QuickJS uses a 16 MiB heap and a 250 ms callback deadline. Each Wasm module gets up to 8 MiB of linear memory and two million fuel units per callback. These are execution limits, not process isolation. Install trusted server resources only.

## Resource storage

SQLite stores data in `data/resource-storage.sqlite3` under the working directory by default. Set `BROKESTAR_RESOURCE_STORAGE` to change the database path. To select PostgreSQL instead, provide `BROKESTAR_RESOURCE_POSTGRES` in the private environment of the server process. Use a dedicated database and role with permission to create and use `brokestar_resource_values` and `brokestar_resource_numbers`. Each running resource uses one connection. Use one numeric loopback address, such as `host=127.0.0.1 port=5432 dbname=brokestar user=brokestar`, or a local Unix socket. For a remote database use a local TLS proxy. Store credentials in a service secret, never in the manifest or client assets.

Lua resources can use `storage.number(key)` to reserve a persistent number for an identity. Calling `storage.number(nil)` allocates the next number for an anonymous session. This sequence is private to the resource and independent of its saved values. Deleting a value never recycles its number.

Both backends implement the same private per-resource key/value API. There is no raw SQL access. A resource may store 4096 keys, up to 128 UTF-8 bytes per key, 32768 bytes per value and 8 MiB total. Use text values for interoperability with JS/Wasm. Lua also supports binary values. Switching databases does not migrate existing records or change player accounts. A failed PostgreSQL connection stops startup instead of falling back to SQLite. Configuration checks use temporary memory stores and never contact PostgreSQL.
