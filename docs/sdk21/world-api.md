# Client Lua: local NPCs, scenarios and experimental objects

## Visual item drops (client Live76 or newer)

Use `entities.create_replica` for a local display model. This API does not create loot, transfer ownership, heal a player or persist an item. Test for the function on older clients.

```lua
local visual
events.on_server("demo:scene", function(row)
    if visual and entities.status(visual) and entities.status(visual) ~= "deleting" then
        entities.delete(visual)
    end
    visual = nil
    if not row or not entities.create_replica then return end
    visual = entities.create_replica{
        model = row.model, x = row.x, y = row.y, z = row.z,
        heading = row.yaw, pitch = row.pitch, age_ms = row.age
    }
end)
```

Send changes only. Position is the server's world reference above the local surface. Heading and pitch are radians (default 0). `age_ms` is the elapsed age at publication (unsigned milliseconds, default 1000); ages of 560 ms or more skip the short fall. Late model streaming adds to that age. The client samples the surface and model bounds. It may report failure instead of leaving an unsafe or hovering visual. Use `entity:status` to handle failures. Only status and deletion are supported after creation. All local actors share the limit of eight per resource and 60 requests per second.

Use a separate server-issued item identifier for pickup. Verify the session, dimension, distance, current offer, inventory and capacity on the server. Commit removal and granting atomically. Clear the visual on removal, dimension change and stream-out. An empty scene or an unavailable model must never grant ownership.

The optional server event `city:itemRules` accepts one integer on Live77+ clients. Send it to the relevant player on join and resource readiness. Mode 0 retains host defaults, 1 suppresses independent story item transfers, and 2 also suppresses on-foot selection. Mode 2 needs a resource handler for slot selection; register `keys.bind("1", ...)` through `"6"` and check a server-issued binding revision. The in-vehicle controller remains separate. This client policy is not an authorization check.

## Actors

Requires a client build with `entities`, `animations`, `natives` and `props`. No server message or protocol change is involved. These NPCs exist on one client for the current session. Never use a local entity ID as a player ID or as evidence for a server reward.

Add the following to the client script listed in your `resource.toml`. Enter the world, press F7 to request an NPC next to you, and press it again to remove the NPC. Choose a clear location. The model must be installed in this game build.

```lua
local actor

keys.bind("F7", function()
    if actor then
        if entities.status(actor) ~= "deleting" then entities.delete(actor) end
        return
    end
    local p = me()
    actor = entities.create_ped{
        model = "ag_beu_player01_m_00",
        x = p.x + 2, y = p.y, z = p.z, heading = p.heading
    }
end)

events.on("entity:status", function(id, state, reason)
    if id ~= actor then return end
    if state == "ready" then
        props.hold(id, "tablet")
        natives.bone_position(id, "skel_r_hand")
    elseif state == "failed" or state == "deleted" then
        actor = nil
    end
    if reason then notify(reason) end
end)

events.on("entity:position", function(id, bone, x, y, z, heading)
    if id == actor then
        print(bone or "root", x, y, z, heading)
    end
end)
```

## Lifetime and commands

`entities.create_ped{model, x, y, z, heading}` uses named fields. Model names contain 1–64 ASCII letters, digits or underscores. Coordinates must be finite and in [-32768, 32768]. Heading is in radians; it defaults to zero. The function returns an opaque integer immediately. The game requests the model, waits for streaming and creates the NPC asynchronously. Wait for `ready` before issuing commands other than delete.

| API | Meaning |
| --- | --- |
| `entities.status(id)` | Current state: `loading`, `ready`, `deleting` or nil for unknown, failed and deleted IDs. |
| `entities.delete(id)` | Cancel a load or remove a live NPC. Discards queued actions for this ID. |
| `entities.move(id,x,y,z)`, `entities.heading(id,radians)` | Change position or heading. |
| `entities.walk_to(id,x,y,z[,pace])` | Give a destination to the game's movement AI. Pace is `"walk"` (default), `"run"` or `"sprint"`. A queued task does not guarantee a walkable route. |
| `entities.clear_tasks(id)` | Cancel a movement task or other activity on this resource's NPC. |
| `entities.freeze(id,bool)`, `entities.visible(id,bool)` | Lock position or change visibility. |
| `entities.collision(id,bool)` | Enable or disable collision on this local NPC. |
| `natives.model_key(name)` | Return the case-insensitive model key as 16 hexadecimal characters. This does not check installation. |
| `natives.position(id)`, `natives.bone_position(id,name)` | Request a world position and the NPC heading. Call `natives.bones()` for the supported bone names. |
| `natives.project(id[,bone[,offset_z]])` | Request HUD coordinates for the root or a bone. Optional vertical offset is in metres, from −4 to 4. |
| `animations.list()`, `animations.play(id,name)`, `animations.stop(id)` | List built-in scenarios, start one (e.g. `dance`, `wait`, `cheer`) or request a normal exit. |
| `animations.scenarios()`, `animations.scenario(id,name[,duration_ms])` | List known full scenario names, or start a named scenario provided by the game. The list is a set of examples, not a restriction. |
| `props.hold(id,item)`, `props.release(id)` | Start `tablet`, `drink` or `smoke`, or exit the current scenario. The game controls whether a prop appears and how it is attached. |
| `props.scenario(id,name[,duration_ms])` | Same as `animations.scenario`. Use a full scenario name that includes an item, e.g. `stand_tablet`. |

Commands return true when queued. Invalid arguments, foreign IDs and rate limits raise Lua errors; use `pcall` when handling variable input. `entity:status(id,state,reason)` reports `ready`, `deleted`, terminal `failed` or a nonterminal operation `error`. A successful world query delivers `entity:position(id,bone,x,y,z,heading)`, where bone is nil for the root. A projection reports `entity:projection(id,bone,x,y)` in 1920 × 1080 HUD units, or nil coordinates when off screen. This is a geometric projection, not a line-of-sight test. All three events are private to the owning resource.

## Named scenarios and pedestrian movement

The short name `"wait"` in `animations.play` refers to the built-in alias. Pass the full name `"stand_wait"` to `animations.scenario`. Full names are case-insensitive and contain 1–64 ASCII letters, digits or underscores. The optional duration is an integer from 0 to 600000 milliseconds; zero or omitted requests no time limit. The game may ignore an unknown or incompatible scenario. A successful enqueue does not confirm playback.

```lua
-- Call after the NPC is ready. Stop the old task before giving a new one.
local function sendToDesk(id, desk)
    entities.clear_tasks(id)
    entities.freeze(id, false)
    entities.walk_to(id, desk.x, desk.y, desk.z, "walk")
end

local function checkOrder(id)
    entities.clear_tasks(id)
    props.scenario(id, "stand_tablet", 5000)
end
```

## Follow a bone with a HUD label

Append this to the first client example, in the same file as `local actor`. Each projection counts against the resource's command budget. The example uses ten per second when its single actor is ready.

```lua
local label, owner
local function hide()
    if label then hud.remove(label) end
    label, owner = nil, nil
end

timers.every(100, function()
    if actor and entities.status(actor) == "ready" then
        natives.project(actor, "skel_head", 0.25)
    else
        hide()
    end
end)

events.on("entity:projection", function(id, bone, x, y)
    if id ~= actor or bone ~= "skel_head" then return end
    if not x then hide(); return end
    if label then
        hud.set(label, {x=x, y=y})
    else
        label = hud.text{text="Reception", x=x, y=y, align="center", size=18}
        owner = id
    end
end)

events.on("entity:status", function(id, state)
    if id == owner and state ~= "ready" then hide() end
end)
```

Bone names: `skel_head`, `skel_spine2`, `skel_l_hand`, `skel_r_hand`, `skel_l_forearm`, `skel_r_forearm`, `skel_l_upperarm`, `skel_r_upperarm`, `skel_l_foot`, `skel_r_foot`. A skeleton that does not contain a requested bone can return an operation error.

## Experimental: local objects and bone follow

This feature requires a matching client and a locally installed object model. The adapter has not been validated in a running game. Test with a small decorative object in a private session. A missing model, wrong entity type or failed creation reports `failed`. Each object ID belongs to one client resource. A resource that streams a server scene must create and manage both local replicas itself; server IDs cannot be used as local handles.

- `entities.create_object{model,x,y,z,heading}` (alias `props.create`) returns an opaque ID and follows the same asynchronous lifecycle as a ped. Use `entities.delete` to remove it. Objects support move, heading, freeze, collision, visible, root position and root projection. Walking, animation and bone queries require a ped.
- `props.attach(objectId,pedId,bone[,dx,dy,dz])` follows a bone on a ready NPC created by the **same client resource**. Both IDs must be ready. Each optional offset is in metres along the world axes, from −4 to 4, default zero. The game loop updates the object's position every simulation frame. Rotation is independent; this is not a physical joint.
- `props.mount(objectId,pedId,bone[,options])` follows a bone with an offset and orientation relative to the NPC's heading. This mode temporarily freezes the object and disables its collisions. Repeating the call updates the pose without losing the original physical settings.
- `props.detach(objectId)` stops following. A missing parent, stale bone or failed update stops following and sends `entity:status` with `error` on the object. After a mount, detaching or switching back to `attach` restores the previous freeze and collision flags; it does not restore the previous position or momentum. A plain `attach` does not change physics. Neither operation deletes either entity.

The optional mount table takes only the following numeric fields. All default to zero.

| Fields | Units and meaning |
| --- | --- |
| `right`, `forward`, `up` | Metres from the selected bone, each from −4 to 4. For a character facing north, positive right points east. As the character turns, right and forward turn too. Up stays vertical. |
| `pitch`, `roll`, `yaw` | Radians, each within ±2π. Pitch and roll set the object's tilt. Yaw is added to the NPC's heading. Individual wrist or finger rotation is not tracked. |

```lua
-- Call showItem with your own installed object name after the first example's actor is ready.
local item
local function showItem(modelName)
    if item or not actor or entities.status(actor) ~= "ready" then return end
    local p = me()
    item = props.create{model=modelName, x=p.x + 2, y=p.y, z=p.z + 1}
end

events.on("entity:status", function(id, status, reason)
    if id ~= item then return end
    if status == "ready" then
        if not actor or entities.status(actor) ~= "ready" then
            entities.delete(item)
            return
        end
        props.mount(item, actor, "skel_r_hand", {
            right=0.02, forward=0.08, up=0.05, pitch=-0.2, yaw=math.pi / 2
        })
    elseif status == "failed" or status == "deleted" then
        item = nil
    elseif status == "error" and entities.status(id) == "ready" then
        entities.delete(id)
    end
    if reason then notify(reason) end
end)
```

## Stream a mounted object to other players

On the **server**, enable [scene_sync](scenes.md) and supply the same mount table as the optional fourth argument to `entities.attach`. Both server IDs must belong to this server resource. Each client waits for its own pair of local handles. The server sends a pose when it changes, and clients follow their own NPC replica between updates.

```lua
-- Server Lua: clerk and parcel are existing entities.create_ped / create_object IDs.
assert(entities.attach(parcel, clerk, "skel_r_hand", {
    forward = 0.06, up = 0.02, yaw = math.pi / 2
}))
local pose = entities.get(parcel).mount
pose.pitch = -0.15
assert(entities.attach(parcel, clerk, "skel_r_hand", pose))
-- Later: entities.detach(parcel) returns it to its server-defined placement.
```

Omit the fourth argument to keep the original position-only behavior. Pass `{}` to follow the NPC heading with all six offsets set to zero. A client with the older `props.attach` but no `props.mount` falls back to the bone origin. The server rejects unknown fields, unsupported bones, non-finite numbers and out-of-range values before replacing the current attachment.

## Object transforms and motion

The following typed operations require a ready object owned by the resource. Detach first. While mounted, manual changes to position, heading, rotation, motion, freezing or collision report an operation error; visibility and queries remain available. Calls are queued in order.

| Call | Effect |
| --- | --- |
| `entities.rotate(item,pitch,roll,yaw)` | Set the object's three world angles in radians (each within ±2π, rotation order 2). |
| `entities.velocity(item,x,y,z)` | Set the world velocity in metres per second. Maximum vector length: 15. |
| `entities.angular_velocity(item,x,y,z)` | Set angular velocity around the world axes in radians per second. Maximum vector length: 2π. |

```lua
-- Leave a decorative model in place and slowly turn it around the vertical axis.
local function display(item, x, y, z)
    props.detach(item)
    entities.move(item, x, y, z)
    entities.rotate(item, 0, 0, 0)
    entities.freeze(item, false)
    entities.velocity(item, 0, 0, 0)
    entities.angular_velocity(item, 0, 0, math.pi / 6)
end
```

Velocity is a one-time request, not a continuous motor. The model's own physics, gravity and contact with the ground can stop it or move it after the call.

Limits: 8 entities per resource, 32 across the client (NPCs and objects combined), 60 commands per resource per second, and 16 ordinary actions per frame across all resources. Streaming has a 10-second timeout independent of the creation task. The client releases outstanding requests and removes owned entities on session reset.

There is no generic native invocation, arbitrary player or vehicle handle, raw animation dictionary playback or custom physical joint. Item scenarios share the same task as animations; `props.release(pedId)` stops the current scenario, while `props.detach(objectId)` controls a separate object.
