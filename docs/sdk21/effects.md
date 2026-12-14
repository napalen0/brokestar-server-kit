# Visual effects and hit feedback · protocol 21

Use the built-in visual channel for nearby trails and bursts. A separate server event tells the reporting player when a hit actually changed another player's health. A visible effect alone never confirms damage.

## What other players see

With combat enabled, the originating client samples a supported in-game effect at most once every 50 ms. It follows one path at a time for up to six seconds. The server validates the sequence, timing and positions, timestamps accepted samples and forwards them to other players within 400 metres of each point in the same dimension.

The observer plays the samples about 100 ms behind server time. It interpolates between nearby points and stops the trail at gaps instead of predicting where it went. A detected burst can produce a brief flash at the last known point. Losing the path without a burst ends the trail silently.

- The overlay shows at most 12 effects at once. It hides during menus and character creation. Changing dimensions or disconnecting clears old tracks.
- Visibility depends on the game build, screen projection and available line-of-sight checks. Missing samples can leave gaps. This is not a shared physics simulation.
- Playback creates no game entities, physical explosions, damage or rewards. The flight messages are internal to the runtime. Do not send them from a resource or replay them as game objects.

## Confirmed player hits

Server validation uses the target's recent position history, with compensation capped at 250 ms. It checks eligibility, timing, distance and [cover](cover.md) before applying damage. The server sends `brokestar:hitConfirmed` to the reporting client after accepting a player hit. The absence of a trail does not invalidate a receipt.

In client Lua:

```lua
events.on_server("brokestar:hitConfirmed", function(sequence, target, amount, remaining)
    notify(("#%d: -%d HP, %d%% remaining"):format(target, amount, remaining))
end)
```

`sequence` identifies the report. `target` is a player session ID, not a persistent character number. `amount` is the server-assessed damage in percentage points; `remaining` is health after applying the damage, floored at zero. Use the event for private UI feedback only. Keep scoring and reward decisions on the server.

## Two-client check

1. Enable the [Pitwall sample](panels.md) and connect two matching clients to the same dimension. Avoid adding the Lua example above a second time.
2. Compare an observer's visual effect with the reporting player's private feedback. A purely visual event should not change health or trigger a receipt.
3. Use F7 to disable Pitwall feedback. The notification should disappear without changing health processing or the observer's effects.
4. Change the observer's dimension. Previous trails should clear, with no replay when returning. Repeat with a short network interruption and check for gaps rather than a persistent trail.
