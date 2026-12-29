# Server scripting (Lua 5.4)

A Brokestar server runs **resources**: folders under `resources/`, each with a `resource.toml`. This page covers Lua 5.4. See the [Server Kit SDK](sdk21/README.md) for JavaScript, WebAssembly, storage and client panels.
The core (sync, accounts, anticheat, moderation) stays in Rust; what a server *plays* is its resources.

```
resources/
  welcome/
    resource.toml
    server/main.lua
```

```toml
name = "welcome"               # = the folder's name; letters, digits, _ and -
version = "1.0"
description = "Greets players and answers /online"
server = ["server/main.lua"]   # run once at start, in listed order
client = []                    # for the players' game: served to them and run in the client Lua sandbox
depends = []                   # resources started before this one
```

`server.cfg`:

```
resources = welcome
# resources_dir = /srv/brokestar/resources   (default: resources/ beside server.cfg)
```

The console's `resources` lists them with their handlers, commands, timers, memory and errors.

## The sandbox

Each resource has a Lua state of its own; its globals are its own. A state has Lua's base library, `table`,
`string`, `math`, `utf8`, `coroutine` and `os.time`/`os.clock`/`os.date`/`os.difftime`, and nothing else:

- no `io`, `os.execute`, `os.getenv`, `os.remove`, `debug`, `package`, `dofile`, `loadfile`, `string.dump`;
- `load` takes text only (never bytecode);
- `require("a.b")` runs `<resource>/a/b.lua` once and returns what it returned; nothing outside the resource;
- at most 64 MB of memory; one call (a handler, a timer, a command) at most 250 ms. A loop that does not end is
  stopped with an error in the log, and the server goes on.

Scripts run in a thread of their own. They never hold the game server's lock: what they ask is carried out by the
server's next tick (1/60 s at 60 Hz), under the server's rules (a teleport is a move the anticheat knows
of, money goes through the accounts service when there is one).

## API

### Events

| | |
|---|---|
| `events.on(name, function(...) end)` | a handler; any number per event |
| `events.emit(name, ...)` | to every resource's handlers of `name` (this one's too), after the current call. Values pass as copies: nil, booleans, numbers, strings and tables of them (functions do not pass) |

The server's events:

| Event | Arguments |
|---|---|
| `resourceStart` | — (after every resource's scripts ran) |
| `resourceStop` | — |
| `playerJoin` | `player` |
| `playerLeave` | `player`, `reason` |
| `playerDeath` | `player`, `killer` (player table or nil) |
| `playerRespawn` | `player` (new living sample following a death) |
| `zoneEnter`, `zoneExit` | `zoneId`, `playerId` (numeric IDs) |
| `chat` | `player`, `text` (a line said to the others; commands and muted players' lines are not) |
| `console` | `line` (a console line the core does not know) |

A `player` is a table: `id`, `name`, `lang`, `account` (nil for guests), `x`, `y`, `z`, `heading`, `dimension`, `money`,
`vehicle` (the server vehicle's id, 0 none), `seat` (-1 the driver), `health` (nil when damage is off), `role`
(`player`, `moderator`, `admin`), `identifier` (when available), `ping` and `model` (when overridden).
The server refreshes snapshots ten times a second. Before the first snapshot only `id`, `name` and `lang` are available in event arguments. Wait for `player.in_world` before applying an appearance.

### Player language (server 0.1.2+)

`player.lang` is available from `playerJoin` onward, including commands, `players.get(id)` and
`players.all()`. It reflects the player’s launcher language when connecting. This is independent
of the server list’s `language` setting. Use it for display only.

The codes are `en`, `ru`, `de`, `fr`, `es`, `pt`, `it`, `pl`, `uk`, `tr`, `nl`, `ja`, `ko`,
`zh` (Simplified Chinese), `zh-TW` (Traditional Chinese), `ar`, `hi`. Regional variants such
as `es-MX` and `pt-BR` map to `es` and `pt`. Unknown languages map to `en`; older servers
omit the field. The field is additive: existing resources and clients work without changes.

Use `players.tell` once per recipient for a localized announcement. `chat.broadcast` sends
the same text to everyone. Create the resource yourself; the base server has no active resources.

```lua
local notice = { en = "Race starts in 60 seconds", es = "La carrera empieza en 60 segundos" }
for _, p in ipairs(players.all()) do
  players.tell(p.id, notice[p.lang] or notice.en)
end
```

### Commands

`commands.add("greet", function(player, args) end)`: `/greet Sam` in the chat calls it with `args = "Sam"`. The core's own
commands (`/help`, moderation, admin) come first; a resource cannot take their names.

### Timers

| | |
|---|---|
| `timers.after(ms, f)` | once; returns an id |
| `timers.every(ms, f)` | again and again, 10 ms at the fastest; returns an id |
| `timers.cancel(id)` | |

### Players and the world

| | |
|---|---|
| `players.all()` | every player (a list of `player` tables) |
| `players.get(id)` | one, or nil |
| `players.allowed(id, object)` | checks the player's access rule; false without a snapshot |
| `players.set_appearance(id, model, outfit)` | apply a validated appearance; `(id, 0, 0)` resets it |
| `players.get_appearance(id)` | current `{model, outfit}` or nil |
| `players.appearance_limits(model)` | 13 slot maxima or nil; see [appearance](sdk21/appearance.md) |
| `players.set_model(id, model)` | model name or numeric key; use 0 for the server default |
| `players.tell(id, text)` | a chat line to one player |
| `players.kick(id, reason)` | |
| `players.teleport(id, x, y, z, heading)` | |
| `players.set_dimension(id, dimension)` | alt:V's dimensions: players see those in theirs |
| `players.give_money(id, amount)` | dollars added (negative: taken) |
| `chat.broadcast(text)` | a chat line to everybody |
| `world.set_time(hour, minute)` | |
| `world.set_weather(name)` | `SUNNY`, `RAIN`, ... |
| `world.set_rules{...}` | changes gameplay rules for the whole server on its next tick |
| `server.console(line)` | a console command, as the server's owner would type it |
| `server.now()` | milliseconds, the server's clock |
| `server.resource` | this resource's name |
| `log(...)`, `print(...)` | a line in the server's log, `[resource] ...` |

Chat text is cleaned as players' chat is (length, control characters).

#### Player lives

With `damage = on`, even when `combat = off`, listen for `playerDeath(player, killer)` and
`playerRespawn(player)` on the server. An unconfirmed attacker or an environmental death gives
a nil killer. A nil killer does not identify drowning. Use the death event for life transitions,
not the ragdoll flag or a locally visible knockout. Respawn confirms a later live health sample.

The two events can share a player snapshot. Rely on the event type, not a second health check.
Set `death_knockdown = on` for a timed wait after **any** death, or `off` for no countdown.
To enable a five-second wait and return to your own spawn points, set
`death_knockdown = on`, `respawn_at_spawn = on`, `respawn_delay_ms = 5000` and
one or more [respawn points](sdk21/lives.md) in `server.cfg`. The server chooses the nearest point
when it accepts zero health. The client preloads the scene and displays a countdown. A teleport
is sent about 500 ms before the deadline. Early health reports cannot shorten the countdown.
For an in-place return, set `respawn_at_spawn = off` with either timer mode. These are server
configuration options, independent of PvP damage, not runtime `world.set_rules` fields.

#### World rules

The initial values come from `server.cfg`. A resource can change any subset during a session. The rules
apply to all dimensions, including players who join later. Each value must be a Lua boolean. An unknown
field or an invalid value rejects the whole call.

| Field | Effect |
|---|---|
| `combat` | Enables weapon and melee controls and replicates combat state. Follows `damage` until explicitly set. |
| `damage` | Enables player damage from the game world and health replication. Setting it to false also disables reported PvP damage. |
| `pvp_damage` | Allows the server to forward player-to-player hits when both combat and damage are enabled. Defaults to true. |
| `population` | Allows the game on each client to generate ambient pedestrians and traffic. Each client generates its own population. |
| `vehicle_loot` | Allows the game's own loot on newly streamed network vehicles. Enabling it does not refill an emptied vehicle. Each copy uses a local inventory. |

A resource can keep gunfire visible and crash damage enabled while blocking reported PvP hits,
ambient traffic and native trunk loot. Put this in the resource's server script:

```lua
world.set_rules{
  combat = true,
  damage = true,
  pvp_damage = false,
  population = false,
  vehicle_loot = false
}
```

### Blips

Blips on the map and radar use the game's own styles and icons.

| | |
|---|---|
| `blips.create{...}` | a new blip; returns its id |
| `blips.set(id, {...})` | changes the fields given, keeps the rest |
| `blips.remove(id)` | |
| `blips.get(id)`, `blips.all()` | this resource's blips, as tables with the fields below and `id` |
| `hash(name)` | the game's hash of a name (joaat, lower case); `"0x..."` is read as hex |

The fields (all optional except the place):

| Field | |
|---|---|
| `x`, `y`, `z` | the place |
| `style` | the look: a style hash or name (`"blip_style_personal_vehicle"`); default `blips.STYLE_FRIENDLY` |
| `sprite` | the icon, over the style's (`"blip_car"`, `0x97BD3C29`) |
| `name` | a text label hash (`0xFF7AEC4E` "Mod Shop"). Without a name a blip shows on the radar but not on the pause map |
| `scale` | size; 1 is the style's |
| `radius` | metres: an area instead of an icon |
| `modifiers` | up to 8 modifier hashes added to the style: `blips.LONG_RANGE` (shown at the radar's edge), `blips.ALL_ZOOMS` (kept at every pause map zoom) |
| `dimension` | only players in this dimension see it (`false` in `set`: everybody) |
| `player` | only this player sees it (`false` in `set`: everybody) |

```lua
local shop = blips.create{ x = -1201.5, y = -1792.0, z = 4.0, style = 0x87F0F086, sprite = 0x97BD3C29,
                           name = 0xFF7AEC4E, modifiers = { blips.LONG_RANGE } }
blips.set(shop, { scale = 1.3 })
```

A server sends each player at most 1000 blips; a blip changed is sent again whole, so move blips seldom (a few
times a second at most) or use the player blips the core already moves.

## Example

```lua
-- Minimal example; add the languages supported by your mode.
local welcome = { en = "Welcome, %s!", es = "¡Bienvenido, %s!" }
local online = { en = "%d online: %s", es = "En línea (%d): %s" }
events.on("playerJoin", function(p)
  players.tell(p.id, (welcome[p.lang] or welcome.en):format(p.name))
end)

commands.add("online", function(p)
  local names = {}
  for _, q in ipairs(players.all()) do names[#names + 1] = q.name end
  players.tell(p.id, (online[p.lang] or online.en):format(#names, table.concat(names, ", ")))
end)
```

## Client events, shared state and storage

Use `events.on_client(name, function(player, ...) ... end)` to receive client messages. The server supplies the sender. Check permissions, input ranges and current server state before making a change. Use `events.emit_client(id, name, ...)` to reply or pass nil as the ID to broadcast.

Use `bags.set_global(key, value)`, `bags.set_player(id, key, value)` and `bags.set_vehicle(id, key, value)` for replicated state. Read it with `bags.global(key)`, `bags.player(id, key)` or `bags.vehicle(id, key)`. Use resource-specific key names. Never put secrets in replicated state.

Global fields and ordinary `set_player` fields are public to all players, including late joiners. Vehicle fields follow the vehicle: clients receive them after the vehicle appears in a visible dimension, forget them when it leaves, and receive the current snapshot when it returns. These fields are not an inventory, ledger, or private messaging channel.

Use the server method `bags.publish_player(subject, key, value, audience [, lifetime_ms])` for narrower delivery. It is also available to JS and Wasm guests. Audience is `"owner"` (the subject), `"visible"` (subject and compatible dimensions, respecting spectator invisibility, **not** distance), `"cabin"` (current occupants including the subject, only after seating), or a list of 1–64 online IDs, bound to those sessions. A list includes only those named. Server resources can still read fields. Recompute the list when membership changes; publishing the same value with a new audience revokes old recipients. Calling ordinary `set_player` with a value instead makes that field public again. Use `nil` to delete it for its current audience.

```lua
-- Server Lua: a gesture with a unique ID and a shared time anchor.
local started = server.now()
bags.publish_player(p.id, "demo:wave", {sequence, started, 1800}, "visible", 1800)
bags.publish_player(p.id, "demo:offer", offerId, {p.id, peer.id}, 10000)
bags.publish_player(p.id, "demo:station", station, "cabin")
bags.publish_player(p.id, "demo:hint", "ready", "owner", 3000)
```

An optional lifetime of 1–600000 ms starts when the script publishes. The server removes the value on expiry even if a script timer stops. A snapshot can include an in-progress action: use its ID and remaining time; never replay a transaction. Disconnecting or leaving the relevant world or seat removes the client copy. A cabin field remains on the subject and will follow them to their next car until cleared or expired. Use a short lifetime or clear the field for car-specific actions. The console `bagstats` reports timed, expired and cabin fields.

Server writes are asynchronous. Reads include your pending change. Use `bags.status_player(id, key, expected)`, `bags.status_vehicle(id, key, expected)` or `bags.status_global(key, expected)` from a later tick to compare the encoded value. `pending` means queued, `applied` means the server has that value (not a client delivery receipt), and `different` includes refusal, replacement and a missing value. A rejected write leaves the previous accepted value intact. Use Lua `nil` for deletion; zero is still a value. Retry only current, idempotent state with a delay and a bound on attempts. Never replay a payment or gesture on this basis.

Community limits count UTF-8 key bytes plus encoded value bytes. A key is 1–64 bytes; the value is at most 32 KiB. Each player or vehicle has at most 64 public fields / 64 KiB, each server resource 3072 / 2 MiB, and the whole server 4096 / 4 MiB. Removing a field, disconnecting or destroying a vehicle releases its allocation. The `bagstats` console command reports active fields and bytes, quota refusals, cleanup and cumulative initial snapshot bytes (excluding frame overhead and vehicle controls).

Keep private, persistent values in `storage.set(key, string)`; read with `storage.get(key)` and remove with `storage.delete(key)`. Use `storage.number(key)` for a stable per-resource number. See [storage limits and database setup](sdk21/README.md#resource-storage) and the [custom appearance example](sdk21/appearance.md).

## Vehicles and zones

Use `vehicles.create{model=..., x=..., y=..., z=..., heading=0, dimension=0}` to reserve a vehicle ID. `vehicles.get(id)` and `vehicles.all()` return snapshots. Use `vehicles.destroy(id)` to request removal of a vehicle created by your resource.

Optional server field `plate_prefix`: 1–6 uppercase ASCII letters or digits. Example:
`local id = vehicles.create{model="burrito", x=x, y=y, z=z, plate_prefix="VAN"}`.
`vehicles.status(id).plate` returns the assigned text (e.g. `VAN01`) or nil for an unnumbered resource vehicle.
Suffixes are unique across current resource reservations in that series. A number follows the vehicle across
driver and dimension changes, and can be reused after removal. Never use a plate for identity or access control.

Each resource can define up to 256 active spheres. Membership uses the exact dimension and an inclusive radius. `zones.players(zoneId)` returns a list of player IDs, or nil if missing. Call `zones.remove(zoneId)` when done.

```lua
local stop = zones.sphere{x=10, y=20, z=3, radius=5, dimension=0}
events.on("zoneEnter", function(zone, id)
    if zone == stop then players.tell(id, "You reached the stop.") end
end)
```

## Current limits

- For an interactive page, bundle an [HTML panel](sdk21/panels.md) with client Lua. External sites and arbitrary file paths are not supported. See the [client reference](https://redsuns.ru/brokestar/wiki/api/client/) for native HUD calls.
- To reload a resource, restart the server. Individual resources cannot be restarted from the console.
