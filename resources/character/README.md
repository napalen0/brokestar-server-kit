# Character studio

Add `character` to the resources list in `server.cfg`, then restart the server. Use the matching server and native studio client.

```ini
resources = character, welcome
```

The studio opens for a new player after spawning on foot. Use the on-screen controls to preview and save a look. To edit again, type `/character` on foot while alive. Cancelling leaves the last saved appearance intact.

## Identity and storage

The server reserves a number when it first sees a player's identity, even if they leave the studio without saving. It uses the account ID if available, otherwise the verified player identity. A guest without either gets a new number on every join and keeps their look for that session only. Names and client-supplied numbers never determine identity.

The server-side Lua call `storage.number(key)` returns a stable, positive integer for that resource and key. Calling `storage.number(nil)` consumes the next number for a guest. SQLite and PostgreSQL allocate numbers in a transaction; the sequence never wraps. Storage supports up to 4,096 persistent number mappings per resource. Guest allocations share one counter row. Back up the entire resource database, including `brokestar_resource_numbers`, before moving a server. Keep the resource name unchanged to preserve its namespace.

Versions 1–3 retain supported models and outfits. The server ignores old user-selected numbers and badge colours. Retired models reopen the studio. The next save uses the compact v2 code for compatible outfits or an extended v3 appearance. No account or number migration is required.

The studio assigns a number only. On servers with the account shop, equipped tags, tag colours and nameplate frames come from the account profile. Editing a character does not grant, replace or unequip these cosmetics.

## Script integration

Listen for saved appearances after load or a successful edit:

```lua
events.on("character:ready", function(id, model, number, colour, outfit)
    log("Player", id, "number", number, "model", model)
    if type(outfit) == "string" then
        local fields = {}
        for n in outfit:gmatch("[^:]+") do fields[#fields+1] = tonumber(n) end
        log("Top", fields[1], "Hair", fields[4], "Shoulders", fields[18] or 0)
        log("Head size", fields[19] or 0, "Neck width", fields[20] or 0)
    elseif outfit > 0 then
        local code = outfit - 1
        log("Top", code % 4 + 1, "Hair", code // 64 + 1)
    end
end)
```

- `id`: current session ID; use this for player API calls.
- `number`: server-issued number in the range 1–2,147,483,647.
- `colour`: reserved for compatibility, always `1`. This also applies to the second field of the `character:badge` player bag. A `character:save` request with any other value is rejected.
- `model`: 0 uses the host default with integer outfit 0. Models 2, 3, 4 and 20 use the native wardrobe. Face IDs 5–9 share model 2 and require a version 3 string outfit. Preserve the face ID from the look, not just the model hash.
- Compact `outfit` (integer 1–256): `1 + (top - 1) + 4*(bottom - 1) + 16*(shoes - 1) + 64*(hair - 1)`. Each slot ranges from 1 to 4.
- Extended `outfit` (string): exactly 13, 18 or 20 colon-separated decimal integers. Fields 1–13 are top, bottom, shoes, hair, hair colour, eyebrows, beard, headwear, glasses, watch, necklace, bracelet and headphones. The first four are one-based. Zero disables an optional item.
- Fields 14–18 are chest, belly, muscle, hips and shoulders. Fields 19–20 are head size and neck width. Each slider uses −5…10, default 0. A missing group defaults to zero. Send both face fields if either is nonzero. When both are zero, the server stores an 18-field outfit instead of 20. Example: `55:2:9:3:0:0:0:12:5:0:0:0:0:0:-1:3:0:0:2:-1`. The server validates all fields against the model family before persistence. Store or forward the value unchanged, preserving its type.
- Family ranges are catalogue limits. The game may reject individual items or combinations. Only the local preview is visible until the server accepts a save. Version 3 requires matching protocol 21 clients and the character resource.

## Controls

Adjust head size and neck width on the hair and face tab. These settings survive preset changes.

On servers with accounts, the heading uses the authenticated in-game nickname. Other servers show a localized heading. Start on the look tab. Choose a custom model and a starting outfit (20 per family), then fine-tune individual items. R chooses a random preset. Keys 1–5 select an available section directly. Tab and Shift+Tab move between look, clothes, hair and face, accessories, and build. Up/Down select a field, Left/Right change the style, and [ / ] change its colourway when available. Page Up/Down jump through large lists by 25 styles. Q/E rotate the view and Z focuses on the selected region. Delete resets a field; U undoes an edit, including automatic compatibility adjustments. Y redoes an edit unless a new change has replaced it. H hides or restores the interface for inspection. While hidden, only rotation and zoom are active; Enter or Backspace first reveals the controls. With the interface visible, Enter saves and Backspace discards the draft.

The women’s motocross jersey, pants and boots are selected together. Known conflicts such as certain boots with baggy trousers, bulky headwear with headphones and jewellery under heavy outerwear are resolved in favour of the last selection. This is a set of rules, not a complete mesh-intersection test. The host default has no editable wardrobe. Native controls depend on the installed game build. Preset names are client UI only: a saved profile contains the model, items and shape.
