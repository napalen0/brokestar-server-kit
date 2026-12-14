# Death and respawn · protocol 21

Use Server Kit 0.1.4 and a matching protocol 21 client. Replace existing lines in `server.cfg`, run `brokestar-server --config server.cfg --check` and restart. No script is required.

```ini
damage = on
death_knockdown = on
respawn_delay_ms = 30000
respawn_at_spawn = on
respawn_point = -1097.667, 939.562, 6.481, 128.2
respawn_point = 1041.044, 2082.492, 3.003, 272.4
```

With damage enabled, **any death** (zero HP after a living sample) enters the selected flow. This includes environmental deaths with `combat = off` or `pvp_damage = off`. A fall at positive HP does not start a timer.

| death_knockdown | respawn_at_spawn | Result |
| --- | --- | --- |
| on | on | Wait, then return to the nearest clinic |
| on | off | Wait, then get up in place |
| off | on | Return to the nearest clinic without a countdown |
| off | off | Get up in place without a countdown |

- The supplied configuration uses 30000 ms and two clinics. Omitting all three settings gives a 5000 ms wait in place. Allowed delays: 1000–600000 ms. Set `death_knockdown = off` to skip the delay, not a zero duration. Death still goes through the server. Network and loading time may be visible.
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
