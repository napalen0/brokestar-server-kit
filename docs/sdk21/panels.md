# Community HTML panels · protocol 21

Add "pitwall" to the comma-separated resources in server.cfg and restart your server.
Press F7 while playing. Choose Enable or Disable. The choice controls the private hit feedback message for this session. Escape closes without changing it.

A server can send an HTML file alongside its client scripts:

~~~toml
name = "pitwall"
client = ["client/main.lua"]
client_files = ["ui/index.html"]
~~~

Client Lua:
~~~lua
keys.bind("F7", function() ui.open("ui/index.html") end)
events.on("ui:result", function(value)
    if value == "on" then notify("Enabled") end
end)
events.on_server("brokestar:hitConfirmed", function(sequence, target, amount, remaining)
    notify(("#%d: -%d HP, %d%% remaining"):format(target, amount, remaining))
end)
~~~

HTML:
~~~html
<button onclick="Brokestar.close('on')">Enable</button>
~~~

The agent checks each file against the manifest hash before starting the resource. Use one self-contained UTF-8 HTML document (128 KiB maximum). Embed styles, scripts and data images. Resource pages have no external network requests, host objects, account API, file access or shared account profile. The launcher hosts one sandboxed panel at a time. Avoid opening a panel during game loading, chat or another menu. A key press is the recommended trigger. Results are strings up to 1024 UTF-16 code units delivered to the requesting resource. Validate each result before use and authorize any changes on the server. A result is never proof of a purchase or identity.

Character creation is independent. See [Character studio](../../resources/character/README.md). To turn it off on your own server, remove character from the resources list.
