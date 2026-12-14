# Build an appearance selector

Server Kit 0.1.5 · protocol 21 · Launcher 1.7.6

Use the server API to choose a model and outfit. Your resource owns the interface, permissions, prices and persistence. The kit does not open a menu on join. The example below is documentation: create these files yourself if you want to try it.

## Server API

| Call | Result |
|---|---|
| `players.appearance_limits(model)` | An array of 13 inclusive slot maxima for a supported model. An unknown integer model returns nil (null in JavaScript and Wasm). |
| `players.set_appearance(id, model, outfit)` | Set a validated appearance for the session. No return value in Lua; null in the guest API. Use `players.set_appearance(id, 0, 0)` to clear the override and restore the host default. |
| `players.get_appearance(id)` | An object with `model` and `outfit` fields, or nil/null if there is no override. |

Use the session ID supplied by the server. These operations are available on the server in Lua, JavaScript and WebAssembly. A successful setter call does not confirm that a particular client has loaded a model. Invalid model/outfit combinations raise a Lua error, throw in JS or trap the Wasm callback. Keep the outfit's original numeric or string type when storing it.

## A menu with two presets and reset

Create a folder named `resources/uniforms`. For this example anyone may choose one of two presets for their own player. Only the server knows which values those presets represent. No client chooses another player's ID or provides raw model data.

`resource.toml`:

```toml
name = "uniforms"
server = ["server/main.lua"]
client = ["client/main.lua"]
client_files = ["ui/index.html"]
```

`ui/index.html`:

```html
<!doctype html>
<meta charset="utf-8">
<title>Choose a uniform</title>
<h1>Choose a uniform</h1>
<button onclick="Brokestar.close('blue')">Team A</button>
<button onclick="Brokestar.close('green')">Team B</button>
<button onclick="Brokestar.close('reset')">Host default</button>
<button onclick="Brokestar.close()">Cancel</button>
```

`client/main.lua`:

```lua
keys.bind("F8", function() ui.open("ui/index.html") end)
events.on("ui:result", function(choice)
    if choice == "blue" or choice == "green" or choice == "reset" then
        events.emit_server("uniforms:select", choice)
    end
end)
```

`server/main.lua`:

```lua
local presets = {
    blue  = {model=2, outfit=1},
    green = {model=2, outfit="2:1:1:1:0:0:0:0:0:0:0:0:0"},
    reset = {model=0, outfit=0},
}
local next_change = {}

local function key_for(p)
    if p.identifier and p.identifier ~= "" then return "uniform:" .. p.identifier end
end

local function apply(p, choice, save)
    if type(choice) ~= "string" then return end
    local preset = presets[choice]
    if not preset or not p.in_world or p.vehicle ~= 0 or p.health == 0 then return end
    local now = server.now()
    if now < (next_change[p.id] or 0) then return end
    next_change[p.id] = now + 1000
    -- Add your team's membership or permission check here.
    local ok = pcall(players.set_appearance, p.id, preset.model, preset.outfit)
    if not ok then
        players.tell(p.id, "That uniform is unavailable.")
        return
    end
    local key = key_for(p)
    if not save or not key then return end
    local stored
    if choice == "reset" then
        stored = pcall(storage.delete, key)
    else
        stored = pcall(storage.set, key, choice)
    end
    if not stored then players.tell(p.id, "Changed for this session only.") end
end

events.on_client("uniforms:select", function(sender, choice)
    local p = players.get(sender.id)
    if p then apply(p, choice, true) end
end)
commands.add("myuniform", function(sender)
    local p = players.get(sender.id)
    local key = p and key_for(p)
    if not key then return end
    local ok, choice = pcall(storage.get, key)
    if ok and choice then apply(p, choice, false) end
end)
events.on("playerLeave", function(p) next_change[p.id] = nil end)
```

Append `uniforms` to `resources` in `server.cfg`. Run `brokestar-server --config server.cfg --check`, then restart the server and reconnect. Press F8 on foot, select a preset and check the result with another player. Cancel sends no change. Wait a second between selections. Change F8 if your mode already uses it.

This example stores a preset name under a verified identifier. Guests without one get a session-only choice. After reconnecting on foot, use `/myuniform` to restore the saved preset. To automate this, wait until the first server snapshot has a player and verified identity; a join event can arrive earlier. Do not key progress by display name or session ID. Keep the same resource name, [server identity](transport.md) and [storage](README.md#resource-storage) when migrating.

## Constructing a custom outfit

Use selectors **2, 3, 4, 5, 6, 7, 8, 9 or 20**. These numbers are catalogue selectors for this API, not raw model hashes. Keep the selector even if two choices share a base model. The pair `0, 0` is reserved for reset.

- **Compact integer, 1–256:** supported by models 2, 3, 4 and 20 only. For top, bottoms, shoes and hair in the range 1–4, compute `1 + (top-1) + 4*(bottoms-1) + 16*(shoes-1) + 64*(hair-1)`.
- **Extended string:** all supported models accept 13, 18 or 20 colon-separated decimal integers, at most 71 ASCII bytes. Use canonical decimals with no spaces, leading zeros or plus signs. Models 5–9 require this form.

| Fields (Lua indices) | Meaning | Accepted values |
|---|---|---|
| 1–4 | Top, bottoms, shoes, hair | 1 through the matching slot maximum |
| 5–13 | Hair colour, eyebrows, beard, headwear, glasses, watch, necklace, bracelet, headphones | 0 through the matching maximum; 0 means no optional selection |
| 14–18 | Chest, belly, muscle, hips, shoulders | Integers from −5 to 10, neutral 0 |
| 19–20 | Head size and neck width | Integers from −5 to 10, neutral 0 |

Use all five body values to include body adjustments. Include both final values for head or neck adjustments. Omitted groups default to zero. A valid index can still produce an unavailable or incompatible item on a particular game build. Test the combinations you offer.

Example in a server-side JavaScript command:

```js
commands.add("showuniform", player => {
    const current = players.get_appearance(player.id);
    if (!current) return players.tell(player.id, "Host default");
    const limits = players.appearance_limits(current.model);
    players.tell(player.id, "Top limit: " + limits[0] + "; outfit: " + current.outfit);
});
```

In Wasm, issue the equivalent UTF-8 JSON requests with [bs.call](README.md#webassembly). For example, `["players.appearance_limits",2]` queries slot limits. For a real callback, read the sender ID from `bs.args` before constructing a request like `["players.set_appearance",7,2,1]`, replacing 7 with that ID. A reset is `["players.set_appearance",7,0,0]`. Do not send internal transport events.

For a custom slider UI, query the active model's limits again whenever the model changes. Check integer types, count, byte length, slot bounds, ownership and any price on the server. Apply only a confirmed selection. Back up persisted choices before changing your catalogue or renaming presets.
