# Live HTML panels · protocol 22

## Named callbacks and structured updates

For your own resource copy `tools/brokestar-panel.js` into the HTML source directory, reference it before your own script, then [bundle the page](panel-build.md). Only the resulting HTML goes in `client_files`. This requires a client with named callback support. The lower-level text bridge below is also available.

~~~lua
local selected = "km/h"
ui.on("units.apply", function(data)
    if type(data) ~= "table" or (data.unit ~= "km/h" and data.unit ~= "mph") then
        return {ok = false}
    end
    selected = data.unit
    ui.emit("units.changed", {selected = selected})
    return {ok = true, selected = selected}
end)
~~~

~~~html
<button id="mph">mph</button><output id="choice"></output>
<script src="brokestar-panel.js"></script>
<script>
const label = document.getElementById("choice");
const unsubscribe = BrokestarPanel.on("units.changed", state => {
    label.textContent = state.selected;
});
document.getElementById("mph").onclick = async () => {
    try {
        const reply = await BrokestarPanel.request("units.apply", {unit: "mph"}, 3000);
        if (!reply.ok) label.textContent = "Invalid choice";
    } catch (error) {
        label.textContent = "Unable to update: " + error.message;
    }
};
</script>
~~~

- `ui.on(name, fn)` registers a synchronous Lua callback for this resource. Each name has one handler, up to 128 per resource. Use `ui.off(name)` before replacing a handler. Only the current panel can call it. Duplicated and stale request IDs are ignored.
- `BrokestarPanel.request(name, data, timeoutMs)` returns a promise for the first Lua result. It allows up to 12 concurrent requests. Timeout: 100–30,000 ms, default 3,000 ms. An error rejects the promise, for example `unknown_method`, `invalid_payload`, `callback_failed`, `invalid_result`, `not_sent`, `busy`, `timeout` or `closed`. A timeout does not undo work. Refresh state before retrying a change.
- `ui.emit(name, data)` sends a structured update. A false return means the panel was not ready or the message could not be queued. Invalid or oversized values raise a Lua error. Register multiple listeners with `BrokestarPanel.on(name, fn)`; call the returned function to unsubscribe. `BrokestarPanel.close(value)` cancels outstanding requests and closes the panel. For a server operation, return a pending acknowledgment, validate the request on the server, then publish the confirmed outcome from Lua with `ui.emit`.
- Use strings without NUL, finite numbers up to ±9,007,199,254,740,991, booleans, null, dense arrays and objects with string keys. Arrays start at 1 in Lua. Use `ui.null` for null inside a table, `ui.array()` for an empty list and `{}` for an empty object. Limits: 10 nested levels, 256 values including the root and 4,096 UTF-8 bytes including framing. Request and event names follow the topic rules below. The prefix `bs:panel:1:` is reserved: those packets do not reach `ui:message`.

## Text messages and the built-in bridge

Use the panel bridge to update an open page from client Lua and handle clicks without closing it. The example below keeps a counter in Lua. Two independent elements subscribe to the same value: a heading and a progress bar. It needs a launcher and client with live panel support. Existing [close-only panels](panels.md) still work.

Create these files under `resources/counter/`.

`resource.toml`:

~~~toml
name = "counter"
client = ["client/main.lua"]
client_files = ["ui/index.html"]
~~~

`client/main.lua`:

~~~lua
local count = 0
local function refresh()
    ui.send("counter:value", tostring(count))
end

keys.bind("F8", function()
    if not ui.ready() then ui.open("ui/index.html") end
end)

events.on("ui:ready", refresh)
events.on("ui:message", function(topic, text)
    if topic == "counter:add" and text == "1" then
        count = math.min(count + 1, 10)
        refresh()
    elseif topic == "counter:reset" and text == "" then
        count = 0
        refresh()
    elseif topic == "counter:cancel" and text == "" then
        ui.close()
    end
end)

events.on("ui:result", function(result)
    if result == "done" then notify("Count: " .. count) end
end)
~~~

`ui/index.html`:

~~~html
<!doctype html>
<meta charset="utf-8">
<title>Counter</title>
<style>
  body { margin: 12vh auto; width: 22rem; background: #102033; color: white; font: 20px system-ui }
  progress { display: block; width: 100%; margin-bottom: 1rem }
  button { font: inherit; padding: .4rem }
</style>
<h1 id="label">Loading…</h1>
<progress id="meter" max="10" value="0"></progress>
<button onclick="Brokestar.send('counter:add', '1')">+1</button>
<button onclick="Brokestar.send('counter:reset', '')">Reset</button>
<button onclick="Brokestar.close('done')">Done</button>
<button onclick="Brokestar.send('counter:cancel', '')">Dismiss</button>
<script>
  Brokestar.on('counter:value', text => {
    document.getElementById('label').textContent = text + ' of 10';
  });
  Brokestar.on('counter:value', text => {
    document.getElementById('meter').value = Number(text);
  });
</script>
~~~

Append `counter` to `resources` in `server.cfg`, run `brokestar-server --config server.cfg --check`, restart and reconnect. With the game focused and other menus closed, press F8. Click **+1** twice: the heading should read **2 of 10** and the bar should fill to 20%. **Done** closes the panel and displays a notification. **Dismiss** and Escape close it silently. Reopening shows the current count; reconnecting resets it.

## Lifecycle and limits

- One interactive panel can be open per game session. Combine multiple components in the same page. Open requests require game focus and are spaced at least 1.5 seconds apart. A successful `ui.open(path)` only queues a request. Wait for `ui:ready` before sending initial state. The browser signals readiness automatically at `DOMContentLoaded`.
- `ui.ready()` applies only to the requesting resource and current panel. `ui.send(topic, text)` delivers text to matching `Brokestar.on(topic, callback)` subscribers. Each subscription returns a function you can call to unsubscribe. `Brokestar.send(topic, text)` triggers `ui:message` in the owning resource. These events do not go to the server.
- Topics are 1–64 ASCII letters, digits or `_.:-`. Text is a string of at most 4,096 UTF-8 bytes. Empty strings and newlines are allowed; NUL is not. Both send calls return a boolean indicating local acceptance, not delivery.
- Keep each direction under 60 messages per second. The bridge polls about every 40 ms, with room for 16 entries per batch. During page startup, up to 15 early browser sends can wait for readiness. Excess messages may be dropped. Send updated state when it changes and request a fresh snapshot if needed.
- `Brokestar.close(value)` returns a string of up to 1,024 UTF-16 code units through the existing `ui:result` callback. Escape, `Brokestar.close()`, Lua's `ui.close()` and the 120-second panel timeout return an empty string. A new panel starts a new message session.
- Use one self-contained UTF-8 HTML file from `client_files` (256 KiB maximum). Embed styles and scripts inline and use data images. The sandbox has no external network, file or account access.
- Several pages with the same styles, fonts and scripts? Put those in `ui/shell.html`, list it in `client_files`, and start each page with the line `<!-- shell ui/shell.html -->`. The game puts the shell in front of the page, and the launcher keeps a frame with the shell already open, so the page appears sooner. The shell may hold only `<style>` and `<script>`, up to 256 KiB; it runs before the page exists, so wait for `DOMContentLoaded` to touch the body. Every opening starts from a clean shell: nothing is kept from the page before.
- Keep large pictures and sounds out of the page in a pack: put `ui/shop.pack` beside `ui/shop.html` and list both in `client_files`. A pack is ASCII JSON, `{"img/car.webp":"data:image/webp;base64,..."}`, up to 1 MiB. Players download it once and the game hands it over right after the page opens. Include `tools/brokestar-pack.js` before your own script and point pictures at `data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7#bs:img/car.webp`: every `<img>` on the page then gets the real file. For addresses kept in a script use `BrokestarPack.fill(photos)`, `BrokestarPack.file(name).then(...)` for other text, and `BrokestarPack.soon(150).then(...)` to show the page with its pictures ready.
- Pictures that several pages show (cars, items) go once into `ui/pictures.lib`: plain text, a line per picture, `bison data:image/webp;base64,...`; names of letters, digits, `_` and `-`; up to 4 MiB. A page gets one when it needs it: `BrokestarPack.img('bison')` gives the HTML of an `<img>` that fills itself, `BrokestarPack.show(img, 'bison')` fills yours, `BrokestarPack.picture('bison').then(src => ...)` gives the address, or `''` for an unknown name.

This counter is local. For shared or persistent changes, send a request from Lua with `events.emit_server` and let the server validate the player, permissions and values before applying it. Treat browser messages and close results as untrusted input.
