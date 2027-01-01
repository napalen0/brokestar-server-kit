# Brokestar server resources · Server Kit 0.1.7 · protocol 22

## Серверный Lua SDK 1

`brokestar-server --sdk-info` выводит JSON без подключения к миру: версия сборки,
редакция, протокол, версия SDK, поддерживаемые возможности (`requires`) и длительности
парных поз в мс (`paired_ms`). Протокол 21 и версия ресурса — отдельные значения.
Перед запуском проверьте `brokestar-server --check --config server.cfg`.
Проверка загружает серверные скрипты; используйте собственные проверенные ресурсы.

```toml
name = "training"
version = "0.1.0"
sdk = 1
requires = ["entities", "actions", "doors", "instances", "weapons", "loadout"]
server = ["server/main.lua"]
```

Старый формат без полей SDK поддерживается. Неизвестная версия, неизвестное или
дублирующееся требование останавливают загрузку всего дерева зависимостей до запуска
скриптов. Требования не выдают прав. Проверить необязательную функцию в Lua:
`platform.version == 1 and platform.supports("doors")`. Список относится к хосту,
не гарантирует наличие нужной анимации, модели или UI на машине игрока.

### Объекты, игроки и двери

```lua
local E = platform.entities
local prop = assert(E.create("object", {model="box", x=1, y=2, z=3}))
local row = assert(E.get(prop))
assert(E.patch(prop, {x=2}, row.revision))
assert(not E.patch(prop, {x=3}, row.revision)) -- версия уже изменилась
assert(E.remove(prop))
```

`E.ref(kind,id)` возвращает ссылку с поколением либо nil. Виды: player, vehicle,
object, ped. Сохраните ссылку перед таймером. При повторном использовании номера
игрока или транспорта `E.get(ref)` старой ссылки вернёт nil. Ссылки не сохраняют
в БД. `players.generation(id)` — номер подключения в этом процессе, не ID аккаунта.
Игроки не создаются и не удаляются через E. Правки версии доступны для своих
объектов и NPC. Для транспорта используйте методы vehicles.

`platform.doors.create{key="sync:door:store",dimension=0,points={{1,2,3}},
access=function(p,index) return p.health>0 end}` создаёт контроллер.
У каждой группы свой ключ и 1–8 точек. В тике вызывайте
`gate.tick(players.all(),server.now())` и читайте `gate.progress(1,server.now())`
от 0 до 1. Для собственного сдвижного объекта:
`platform.doors.slide{key="sync:door:gate",entity=prop,delta={2,0,0}}`
до удаления prop. Для встроенной двери карты потребуется обработчик на клиенте.

### Действия, миры и временное снаряжение

```lua
local A = platform.actions
assert(A.define("greet", A.duration("handshake"), "handshake"))
-- В обработчике после проверки права на действие и согласия:
local function greet(first,second)
  return A.begin(first,second,"greet",function(p,q) return p.health>0 and q.health>0 end)
end
```

Позы: handshake, cuff, search, escort, treat, transfer. Длительности фиксированы,
неизвестная пара отклоняется. `A.cancel(id,"cancelled")` прерывает действие.
При удалении, изменении мира или потере условий проверка прерывает сцену.
Анимация сама не лечит, не списывает деньги и не переносит предметы.

Действия одного игрока: `A.play(id,"water")` запускает готовый предмет игры,
`A.compose(name,spec)` описывает своё действие из анимаций и моделей игры, без
изменения клиента. Требование в `resource.toml`: `solo_actions`. Подробно:
[Действия игрока](actions.md).

Для формы, наручников, телефона, переноски грузов и личных таймеров
добавьте `presentation` в `requires`. См. [Состояние персонажа](presentation.md).

`local ticket=platform.instances.move(ref,26,2500)` запрашивает переход игрока;
nil означает отказ. В следующих тиках проверяйте `platform.instances.status(ticket)`:
pending → arrived, либо stale, diverted, timeout. Таймаут в мс (100–30000).
Запрос не подтверждает переход. При отмене отдельно запросите возврат и проверьте
его факт. Новый запрос заменяет старый билет этого ресурса.

`platform.weapons.set(id,0x298D4E30)` публикует владельцу состояние руки;
для отзыва передайте nil. `platform.weapons.status(id,model)` проверяет публикацию,
не наличие оружия в игре. Допустимы модели из списка сервера. Вариант `set(id,model,ticket,amount)` принимает целый положительный номер выдачи и от 1 до вместимости магазина патронов. `status` принимает те же параметры. `sling(id,model)` публикует модель для видимых игроков, nil снимает её. Без клиентского обработчика публикация состояния сама не создаёт модель.

Временная выдача: `L=platform.loadout`. После проверки участника в подготовительном
мире вызовите `local loan=L.issue(ref,0x298D4E30,send)`. Реализуйте
`send(id,token,phase)` в своём ресурсе (1 — запрос, 2 — активно, 0 — отзыв).
Убедитесь, что ответ пришёл от нужного игрока; передайте фактический ID отправителя
в `L.ack(loan,sender.id,token,model)`. После успешного ответа запросите переход.
Только при arrived вызывайте `L.activate(loan,ticket)`. Продлевайте через
`L.refresh(loan)` раз в 1–2 секунды, при выходе вызывайте `L.revoke(loan)`.
Без продления выдача истекает через 6500 мс. Это серверный жизненный цикл
в пределах ресурса: собственный клиентский обработчик, правила урона, сохранение
и возврат игрока реализует автор режима. Временная выдача не создаёт предмет в БД.

## Guides

[Lua scripting](../scripting.md).

| Guide | What to check |
| --- | --- |
| [Encrypted transport](transport.md) | Server identity, client trust and TCP/UDP configuration |
| [HTML panels](panels.md) | Write a client Lua menu and deliver one HTML file |
| [Appearance](appearance.md) | Build your own outfit selector, validate model limits and save a choice |
| [Remote players](actors.md) | Movement, grapples, recovery and passenger entry |
| [Player lives](lives.md) | Any death, with or without a knockdown timer, custom destinations and Lua events |
| [Vehicles](vehicles.md) | Steering, cornering, aircraft, collisions and diagnostic traces |
| [Player actions](actions.md) | Your own animations and hand props from server Lua, or the game's own items |
| [Player presentation](presentation.md) | Uniforms, restraints, phone, parcels, private timers and targeted effects |
| [Player HUD](hud.md) | Personal objectives, GPS, contextual hints, character number and card balance |
| [Inventory UI and names](player-ui.md) | Private inventory snapshots, quick slots, radial selection and per-viewer labels |
| [Shared scenes and transport](shared-scenes.md) | Late viewers, counters, safes, alarms, rear seats and vehicle signals |
| [Project entry](projects.md) | Server access and a project-owned HUD |
| [Trails and hit feedback](effects.md) | Cosmetic effects versus confirmed player damage |
| [Map cover](cover.md) | Static meshes, map volumes and approximate vehicle cover |
| [Inventory](inventory.md) | Stack size, weight limits, transfers and item metadata |
| [Direct SQLite](sql.md) | Resource-private statements, bound parameters and transactions |
| [Server workers](workers.md) | Protocol for Node.js, Python and .NET |
| [Live HTML panels](nui.md) | Two-way interaction without closing the page |
| [Panel bundler](panel-build.md) | Package local HTML, scripts, styles and images into one panel |
| [Health and freeze](vitals.md) | Heal or revive a player and control movement |
| [Local NPCs](world-api.md) | Local entities, scenarios, props and bone coordinates |
| [Shared NPC scenes](scenes.md) | Server placement, private dimensions, distance and late joining |
| [Map editor](maps.md) | Edit world.json offline and reload a whole server layer with reloadmap |
| [Vehicle API](vehicle-api.md) | Doors, trunk, windows, vehicle health and scripted fuel |
| [Voice channels](voice.md) | Radios, two-party calls, recipient mutes and permissions |

- Check the server console with `resources` for handler, command, timer and callback error counts. Each resource shows callback count, mean and maximum elapsed time in microseconds since startup, including synchronous database calls. Figures refresh every two seconds. Memory is the Lua state only.

## Entry points

```toml
name = "my_mode"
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
| players | `get`, `all`, `tell`, `allowed`, `teleport`, `set_model`, `set_appearance`, `get_appearance`, `appearance_limits`, `set_dimension`, `set_health`, `heal`, `revive`, `freeze` |
| inventory | `define`, `set_limits`, `add`, `remove`, `transfer`, `clear`, `list`, `status`, `count` |
| sql | `execute`, `query`, `transaction` |
| chat | `broadcast` |
| entities | `create_ped`, `get`, `all`, `set`, `delete` |
| storage | `get`, `set`, `delete` |
| bags | `global`, `player`, `vehicle`, `set_global`, `set_player`, `set_vehicle`, `publish_player`, `status_global`, `status_player`, `status_vehicle` |
| world | `set_time`, `set_weather`, `set_rules` |
| vehicles | `create`, `get`, `destroy`, `all`, `status`, `set_door`, `set_trunk`, `set_window`, `set_health`, `release_health`, `set_fuel` |
| voice | `radio`, `call`, `answer`, `leave`, `mute`, `status` |
| blips | `create`, `get`, `remove`, `set`, `all` |

Use JSON-compatible values: UTF-8 strings, finite numbers, booleans, arrays and string-keyed objects. A missing value is `null`. Use strings for exact IDs beyond the safe integer range of JS. Do not mix named keys with positional entries in Lua arrays sent to guests.

## WebAssembly

Use a standalone wasm32 module without WASI. Rebuild with `wat2wasm check.wat -o check.wasm` (WABT). Export one linear memory named `memory` to use the imports below.

- Export a function with signature `() -> ()` named `on_playerJoin`, `command_example`, or `client_example` to handle a server event, the command `/example`, or a client event respectively. Change the part after the first underscore to select another event or command.
- Import `bs.args(out, capacity) -> length` to copy the callback argument array as UTF-8 JSON.
- Import `bs.call(ptr, length, out, capacity) -> length` to send UTF-8 JSON such as `["storage.get","calls"]`. The output is a JSON value, with no trailing NUL. Reserve 65536 bytes before invoking operations with side effects; a short buffer traps after the operation.
- Import `bs.reply(ptr, length) -> ()` inside a command to tell only its sender a UTF-8 message (up to 512 bytes).
- All lengths and offsets use i32. Out-of-bounds memory, unsupported imports and invalid requests trap.

Limits: eight JS/Wasm entries per resource, 2 MiB per file, 256 registered handlers per JS context or Wasm instance, 256 calls to the game API per callback, 64 KiB per JSON message, 32 arguments. QuickJS uses a 16 MiB heap and a 250 ms callback deadline. Each Wasm module gets up to 8 MiB of linear memory and two million fuel units per callback. These are execution limits, not process isolation. Install trusted server resources only.

## Resource storage

SQLite stores data in `data/resource-storage.sqlite3` under the working directory by default. Set `BROKESTAR_RESOURCE_STORAGE` to change the database path. To select PostgreSQL instead, provide `BROKESTAR_RESOURCE_POSTGRES` in the private environment of the server process. Use a dedicated database and role with permission to create and use `brokestar_resource_values` and `brokestar_resource_numbers`. Each running resource uses one connection. Use one numeric loopback address, such as `host=127.0.0.1 port=5432 dbname=brokestar user=brokestar`, or a local Unix socket. For a remote database use a local TLS proxy. Store credentials in a service secret, never in the manifest or client assets.

Lua resources can use `storage.number(key)` to reserve a persistent number for an identity. Calling `storage.number(nil)` allocates the next number for an anonymous session. This sequence is private to the resource and independent of its saved values. Deleting a value never recycles its number.

Both backends implement the same private per-resource key/value API. The separate `sql` and `inventory` APIs always use their own SQLite databases. A resource may store 4096 keys, up to 128 UTF-8 bytes per key, 32768 bytes per value and 8 MiB total. Use text values for interoperability with JS/Wasm. Lua also supports binary values. Switching databases does not migrate existing records or change player accounts. A failed PostgreSQL connection stops startup instead of falling back to SQLite. Configuration checks use temporary memory stores and never contact PostgreSQL.
