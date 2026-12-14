# Death and respawn · protocol 21

Server Kit 0.1.5 ships with damage, knockdown and automatic routing switched off. To enable environmental deaths with an immediate return in place, change these settings in `server.cfg`. Keep just one line for each setting. No script is required.

```ini
damage = on
combat = off
death_knockdown = off
respawn_at_spawn = off
```

For a five-second wait, change the knockdown setting and add the duration:

```ini
death_knockdown = on
respawn_delay_ms = 5000
```

To choose a destination, set `respawn_at_spawn = on` and add a separate `respawn_point = x,y,z,heading` line per location, replacing all four placeholders with your own numbers. The game port stays closed during `brokestar-server --config server.cfg --check`. Restart normally after the check.

With damage enabled, **any death** (zero HP after a living sample) enters the selected flow. This includes environmental deaths with `combat = off` or `pvp_damage = off`. A fall at positive HP does not start a timer.

| death_knockdown | respawn_at_spawn | Result |
| --- | --- | --- |
| on | on | Wait, then return to the nearest point |
| on | off | Wait, then get up in place |
| off | on | Return to the nearest point without a countdown |
| off | off | Get up in place without a countdown |

- The timer is off unless you set `death_knockdown = on`. When enabled, it defaults to 5000 ms. Allowed delays: 1000–600000 ms. A zero duration is invalid. Network and loading time may still be visible.
- Destinations have no automatic icons by default. To mark configured points as hospitals, set `respawn_hospital_blips = on` with `respawn_at_spawn = on`. For custom icons, leave it off and use the [blip API](../scripting.md).
- Distance uses X/Y; heading is in degrees. Without points, routing uses `spawn`, then falls back to the death location. Check floor and exit on your build.
- The timer and destination are configuration options, not fields of `world.set_rules`.

## Receive life events

Append `life_log` to `resources` to try the included Lua example. It logs one transition at a time and sends private messages. QuickJS alternative: replace the manifest's server entry with `server = ["server/main.js"]` and use this JavaScript file:

```js
events.on("playerDeath", (p, killer) => {
    log("death", p.id, killer?.id ?? "unknown");
});
events.on("playerRespawn", p => players.tell(p.id, "Welcome back."));
```

Wasm: export `on_playerDeath` and `on_playerRespawn` with () → () and read [player, killer] or [player] using `bs.args`. See [the SDK](README.md). An unconfirmed killer is nil in Lua or null in JS/Wasm; it does not identify a cause. Events may share a player snapshot. Use the event name rather than a second HP check. On disconnect clean up per-session state in `playerLeave`. Do not schedule a second teleport.
