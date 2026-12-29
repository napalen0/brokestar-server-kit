# Server vehicles

`vehicles.status(id).lights` reports the server override when set, otherwise the last state from the simulator. Check bit 2 for headlights, bit 8 for high beam, 16 for left and 32 for right. Both indicators together (48) mean hazards. These flags describe appearance and do not grant control.

`owner_only_driving = on` reserves the wheel for the creator or the assigned driver of a resource vehicle. With that rule enabled, `share_garage = on` allows other players to drive unlocked account garage cars. This option defaults to off for Community. It does not turn a script vehicle into a garage car. The last occupant leaving a personal vehicle starts the empty timer (`empty_vehicle_secs`, default 60). Resource vehicles need their own retirement policy.

The server can spawn vehicles, read their replicated condition and control vehicles created by the same resource. Lua, JavaScript and Wasm use the same `vehicles` methods. Use a matching client build for driver-side overrides.

```lua
local van = vehicles.create {model="burrito", x=4, y=5, z=6, heading=0, dimension=0, plate_prefix="VAN"}
local plate = vehicles.status(van).plate -- e.g. VAN01
assert(vehicles.set_fuel(van, 80))
assert(vehicles.set_window(van, 0, true))
assert(vehicles.set_trunk(van, true))
timers.after(5000, function()
    if vehicles.set_trunk(van, false) then
        timers.after(1000, function() vehicles.set_trunk(van, nil) end)
    end
end)
```

`plate_prefix` is optional (1–6 uppercase ASCII letters or digits). The server reserves a
two-character suffix for this resource vehicle. The plate stays with the same vehicle
through driver changes. A removed vehicle's number can be reused. Use the vehicle ID and
generation for decisions about access, never the displayed text.

Choose a supported model and a clear spawn position in your world. Script vehicles are removed when the resource stops. The creator resource retains permission to modify a vehicle even when a player takes the wheel. `vehicles.get(id).owner` is the current player simulating motion, not the name of the resource.

| Method | Effect |
| --- | --- |
| `vehicles.create({model,x,y,z,heading?,dimension?})` | Reserve and return a vehicle ID. Heading is in radians. |
| `vehicles.get(id)`, `vehicles.all()` | One vehicle or a list: ID, model key, position, heading, dimension, owner, creator, resource name when present. |
| `vehicles.status(id)` | Read a condition snapshot, or nil/null for an unknown vehicle. |
| `vehicles.set_door(id, index, open)` | Pin a door open or shut. Pass nil/null for game control. Index 0 front left, 1 front right, 2 rear left, 3 rear right, 4 hood, 5 trunk. |
| `vehicles.set_trunk(id, open)` | Same as door 5. This changes the visible panel, not storage permissions. |
| `vehicles.set_window(id, index, down)` | Lower or raise side glass 0–3. Uses the same window state as the driver command; the driver can change it later. |
| `vehicles.set_health(id, body, engine)` | Pin body and engine health at integer values 0–1000; 1000 is undamaged. This does not replace missing doors or repair broken glass or tyres. |
| `vehicles.release_health(id)` | Allow the current simulator to report health again. |
| `vehicles.set_fuel(id, percent)` | Set a replicated integer percentage 0–100, or nil/null to remove it. The game mode implements consumption and any effects of an empty tank. |
| `vehicles.destroy(id)` | Remove the resource's vehicle. |

Setters and destroy return true when queued; false for missing, foreign, player-created or already removed vehicles. Invalid arguments raise a script error. Vehicle IDs are reused: discard old IDs on removal. An accepted command changes server state; it cannot add a door to a model that lacks one. Broken doors, seat transitions and server restrictions on trunk access can affect the visible result.

## Vehicle lights

`vehicles.set_lights(id, mask)` sets the light switches on a vehicle created by this resource. The complete mask combines one beam mode (0 off, 2 low, 10 high) and one signal mode (0 none, 16 left, 32 right, 48 hazards). Other bits are invalid. For example, `vehicles.set_lights(van, 2 + 48)` keeps low beams and hazards on together. Use 0 for explicitly off and Lua `nil` or JS/Wasm `null` to return control to the simulator.

`vehicles.status(id).lights` reports the server state, not a graphics check. Updates are replicated to observers, including late arrivals. The read-only vehicle bag `bs:lamps` carries a numeric override including zero; it is absent after release. Brake lights follow driver input and cannot be set with this mask.

## Reading state

`status` returns `body`, `engine`, `health_controlled`, `engine_running`, optional `fuel`, `speed` in metres per second, `trailer` (0 if none), optional `dirt` (0–100) and `damage` (bit field). `doors` is the six-bit open mask; `trunk` is the open bit for index 5. `door_mask` marks pinned doors. `window_mask` identifies windows with a known control setting, and `windows_down` identifies the lowered ones. A bit at index `i` has value `1 << i`. The current scene supplies motion and damage on a roughly 100 ms script refresh. These readings are not a persistent garage record.

JavaScript example for a vehicle belonging to this resource:

```js
function refuel(id, amount) {
    const state = vehicles.status(id);
    if (!state || state.fuel == null || !Number.isInteger(amount) || amount <= 0) return false;
    return vehicles.set_fuel(id, Math.min(100, state.fuel + amount));
}
```

In Wasm send e.g. `["vehicles.set_trunk",7,true]` through `bs.call`; send `null` in place of `true` to release. On client Lua the reserved vehicle state bag `bags.vehicle(id, "bs:vehicle")` contains the configured override fields `mask`, `doors`, optional `body`, `engine`, `fuel` while the vehicle is visible. The bag disappears when no override remains. It is read-only and replicated on initial join and changes of dimension. Set values from the server with the methods above. For movement and diagnostics see [Vehicles](vehicles.md).
