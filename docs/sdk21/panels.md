# Community HTML panels · protocol 22

## Choosing how a page appears

Add `"panel_roles"` to the resource's `requires` list if you use the second
argument to `ui.open`. It selects the behavior of this page for the lifetime
of its window. For example, `ui.open("ui/dispatch.html", "phone")` requests
the handset display. The HTML file must be in `client_files`.

| Role | Behavior |
| --- | --- |
| `page` or omitted | Ordinary sandboxed HTML |
| `inventory` | Inventory panel with local ammunition updates when available |
| `phone` | Handset screen with a window fallback |
| `terminal` | Terminal screen with a window fallback |
| `dialogue` | Conversation with a nearby speaker when available |
| `consultation` | Consultation view with a supported speaker |
| `emotes` | Select a supported animation with the result `emote:name` |
| `interaction` | Interaction menu with notifications |

Page roles grant no account permissions. The launcher and client must both
support panel roles. Version 1.8.10 predates this API. Use `keys.bind("E", ...)`
when a resource needs to own the interaction key while its binding is active.

## Example

This optional example lets a player choose local display units with F7. It does not change the game's settings. Create the following files under `resources/units/` on your server.

`resource.toml`:

~~~toml
name = "units"
client = ["client/main.lua"]
client_files = ["ui/index.html"]
~~~

`client/main.lua`:
~~~lua
local unit = "km/h"
if ui.preload then ui.preload("ui/index.html") end
keys.bind("F7", function() ui.open("ui/index.html") end)
events.on("ui:result", function(value)
    if value ~= "km/h" and value ~= "mph" then return end
    unit = value
    notify("Display units: " .. unit)
end)
~~~

Optional `ui.preload(path)` is available only during initialization. It returns
`true` for a cached page or a successful load. Each resource can cache two
declared HTML files, at most 4 MiB each. On failure it returns `false`;
`ui.open` can still load the file normally. Replacing a resource clears its cache.

`ui/index.html`:
~~~html
<!doctype html>
<meta charset="utf-8">
<title>Display units</title>
<h1>Display units</h1>
<button onclick="Brokestar.close('km/h')">km/h</button>
<button onclick="Brokestar.close('mph')">mph</button>
<button onclick="Brokestar.close()">Cancel</button>
~~~

Append `units` to `resources` in `server.cfg`, run `brokestar-server --config server.cfg --check`, then restart and reconnect. Press F7 and choose a unit: only your client should show the notification. Cancel leaves the previous choice intact. Use the local variable in your HUD code; the selection resets on reconnect.

The agent checks each file against the manifest hash before starting the resource. Use one self-contained UTF-8 HTML document (4 MiB maximum). Embed styles, scripts and data images. Resource pages have no external network requests, host objects, account API, file access or shared account profile. The launcher hosts one sandboxed panel at a time. Avoid opening a panel during game loading, chat or another menu. A key press is the recommended trigger. Results are strings up to 1024 UTF-16 code units delivered to the requesting resource. Validate each result before use and authorize any changes on the server. A result is never proof of a purchase or identity.

For a server-approved choice that other players can see, follow the [appearance guide](appearance.md).
