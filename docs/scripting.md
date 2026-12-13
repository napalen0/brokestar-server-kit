# Server scripting (Lua 5.4)

A Brokestar server runs **resources**: folders under `resources/`, each with a `resource.toml` and Lua 5.4 scripts.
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
| `chat` | `player`, `text` (a line said to the others; commands and muted players' lines are not) |
| `console` | `line` (a console line the core does not know) |

A `player` is a table: `id`, `name`, `lang`, `account` (nil for guests), `x`, `y`, `z`, `heading`, `dimension`, `money`,
`vehicle` (the server vehicle's id, 0 none), `seat` (-1 the driver), `health` (nil when damage is off), `role`
(`player`, `moderator`, `admin`). It is a copy, ten times a second.

### Player language (server 0.1.2+)

`player.lang` is available from `playerJoin` onward, including commands, `players.get(id)` and
`players.all()`. It reflects the player’s launcher language when connecting. This is independent
of the server list’s `language` setting. Use it for display only.

The codes are `en`, `ru`, `de`, `fr`, `es`, `pt`, `it`, `pl`, `uk`, `tr`, `nl`, `ja`, `ko`,
`zh` (Simplified Chinese), `zh-TW` (Traditional Chinese), `ar`, `hi`. Regional variants such
as `es-MX` and `pt-BR` map to `es` and `pt`. Unknown languages map to `en`; older servers
omit the field. The field is additive: existing resources and clients work without changes.

Use `players.tell` once per recipient for a localized announcement. `chat.broadcast` sends
the same text to everyone. The bundled `welcome` resource includes all 17 translations.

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
-- Minimal example; see resources/welcome/server/main.lua for all languages.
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

## Current limits

- 3D labels and arbitrary HTML pages are not exposed as a community resource API yet. Server vehicles, spherical
  zones, and per-resource persistent storage are available in the server Lua runtime. Client HUD calls remain the
  native overlay API described in the [client reference](https://redsuns.ru/brokestar/wiki/api/client/).
- To reload a resource, restart the server. Individual resources cannot be restarted from the console.
