# Server performance

## Large groups and motion traffic

On servers configured for at least 128 slots the server requests a UDP receive
buffer of 2 KiB per slot, up to 4 MiB. It keeps larger host defaults. A lower
OS limit is reported at startup; some kernels round or double the request.
This cushions simultaneous arrivals, not sustained overload. Check UDP receive
drops on the host as well as server counters: datagrams rejected by the kernel
will not appear as application errors. Increase the population in stages and
compare tick delays, pickup time for passengers and upload rate at each step.
A configured slot count does not guarantee capacity.

- `cache_motion=on` (default) shares the work of preparing movement updates
  for compatible recipients during the same tick. Visibility, timestamps and
  the packet format stay the same. Disable it for a CPU comparison.
- `idle_motion=off` (default) keeps the regular schedule. Setting it to `on`
  in a crowd (48 or more connections) preserves the once-a-second update
  for stationary characters more than 35 m away and drops their additional
  identical samples. A character must stand still for 1.2 s first. Movement,
  a turn, a change in health or a new action restores its normal schedule.
  Passengers, combat, active animations, voice, the spectator's target and
  nearby characters keep their original rates. The server also allows 1.2 s
  at full cadence after joining, changing dimension or changing focus.
  `perf` reports these skipped rows as `idle_skipped`. Measure this separately
  from the soft target below. Revert to off for a comparison.
- `motion_kbps=0` (default) turns off bandwidth shaping. An integer from 128
  through 65536 sets an experimental soft target in decimal kbit/s per
  recipient for movement only. Restart after changing these settings.
  Leave room for voice, reliable events and network overhead.
- When a target is set, ordinary movement may be sent less often. Vehicles,
  passengers, active combat, changes of activity and spectator focus can
  exceed the target. An ordinary update waiting 750 ms gets priority at
  its next scheduled opportunity. This does not guarantee delivery or a
  maximum display delay. Distant entities can be scheduled only once a second.
- In `perf`, `budgeted` counts recipient ticks with a target, `protected`
  counts priority player rows during contention, `deferred` counts skipped
  movement samples and `over_budget_bytes` counts bytes beyond the available
  allowance. A skipped sample is replaced by the current position at the next
  opportunity. Do not select a target based on bandwidth alone: compare how
  old the last displayed position is on a receiving client in a crowd.

## Selection and diagnostics

The default `interest_mode=auto` narrows the movement snapshot before the
normal cadence and visibility checks. It switches to the full input on small
or crowded scenes. The server samples full comparisons and falls back to the
previous selector if results differ. `interest_mode=legacy` disables the new
selector; `interest_mode=compare` calculates both and only sends the original
result. Use comparison mode for testing, as it costs more CPU. Restart after
changing this setting. The setting does not reduce the far update rate or
change the wire format.

The `interest` server command reports cumulative totals since startup.
`rows` and `candidates` are mean input counts per recipient, before the final
visibility checks. `build_us` is the mean index build time per indexed tick.
`legacy_us` and `indexed_us` measure selection per compared recipient.
`full` includes small scenes. `mismatches` includes ordering and value
differences; `missing` and `extra` count differing entities. A nonzero
`udp_errors` counter indicates a local socket send failure. Successful
socket writes do not establish delivery or low latency.

With `packed_frames=on` (default), compatible agents can opt in separately for
each connection. Older clients keep regular frames. Disable this option and
restart for a direct bandwidth comparison. It has no effect on entity
selection, timestamps, aiming, vehicles, map visibility or script events.
The benefit depends on the scene; a busy vehicle or firefight has more data
than an idle character. No previous packet is required to decode a frame.

Use `perf` in the server console to measure load since the last call. Run it once to start a new interval and again after a representative session. Compare similar player counts and locations: 50 players at one intersection generate more traffic than 50 players spread across the map.

| Metric | What to look for |
| --- | --- |
| Ticks per second | Compare the measured rate with `tick_hz` in `server.cfg`. A 60 Hz target leaves about 16.7 ms per tick. |
| Longest tick and late ticks | Occasional spikes can interrupt movement even when the average rate looks healthy. |
| Time under lock | How long other operations wait for shared game state during a tick. |
| Send time | Use elapsed time to assess the tick budget. Work on different threads can overlap. |
| Datagrams and outbound Mbit/s | Compare with your host's upload capacity. Allow room for other services and peak traffic. |
| select / encode / socket | Total worker time per tick in each phase, in ms. Workers run in parallel. |
| wait | Time the tick thread spent waiting after finishing its own batch. Already included in send time. |
| packed / recipients | Recipient ticks using packed frames versus all recipient ticks, including empty selections. |
| near / far / no_focus / cars | Selected person rows within 350 m, farther away or without a focus; vehicle rows counted separately. |
| oldest_ms / max_peer_bytes | Oldest selected sample at the snapshot clock; maximum bytes sent to one peer in one tick. Neither measures latency at the client. |
| send_errors / tick_ms | Local send errors during this interval; p50, p95 and p99 work time rounded up to 0.25 ms. Outgoing rate covers snapshot and look datagrams including transport framing, excluding IP, UDP, voice and TCP overhead. |

The oldest selected samples are also separated into people (`ped_age_ms`),
vehicles moving at 0.1 m/s or more (`moving_age_ms`) and slower vehicles
(`stationary_age_ms`). A parked vehicle may retain its last state for hours.
These are server-side sample ages, not network transit times.

## Combat

`gunfire` in the server console totals ranged contacts for current
connections. `shots` counts usable changes of the wrapping shot counter,
not ammunition. `matched` is the number of reports linked to a change;
`applied` counts those that passed validation and changed health. A miss,
cover or invalid direction may consume a match without doing damage.
`waited` counts reports received before an eligible movement update,
`waiting` is the current count, and `missing` counts unmatched reports
after waiting. Leaving the world or changing rules can cancel a wait.

The server uses the actor's position, weapon and aim from the observed
shot. The first state establishes a baseline. Duplicate counters cannot
grant a second hit. A counter jump of 1–4 is one observed pose, not a
queue of reconstructed bullets. The latest pose can be used once within
320 ms; the permitted clock lead is 35 ms. The connection's reader can
wait up to 70 ms for a reordered update without holding the world lock.
Other traffic on that same reliable connection may queue during this wait.
The shot counter is client supplied: this is not server-side ammunition
accounting or proof of a projectile. Protocol 21 carries no per-projectile
identifier. Rapid bursts can coalesce. Test under realistic delays.

## Vehicle control

`vehicleauthority` reports live vehicles. `driven` requires a confirmed
driver, `passive` is an assigned simulator without a seated driver, and
`unowned` has no simulator. A passenger or a reservation cannot take the
wheel. Exiting clears driver input but preserves rolling motion. An absent
driver loses the seat after three seconds without player samples, checked
once per second. A simulator outside the vehicle's world loses control.

`stale` counts rejected vehicle samples with timestamps outside the allowed
window. `neutralized` counts passive samples that advertised active input
or horn. These counters expire with the car, not with the network ID.
They are diagnostic counts, not a basis for sanctions. With no clock a
legacy sender waits a 400 ms reordering window after a control boundary;
once it sends a valid timestamp it cannot revert to unstamped samples
during that assignment. Timestamps are not proof of client behaviour.

Garage vehicles and vehicles managed with `set_condition` retain health
loss and broken parts until explicitly serviced. The simulator receives
the current condition before a health override is released, even though
it gets no echoes of its own movement packets. On an unowned vehicle a
validated hit is applied to the parked state instead of being forwarded.

## Vehicle appearance

With `vehicle_looks=on` (default), compatible clients receive a complete
plate and set of parts together when the appearance changes. Older clients
continue to receive the two ordered messages. The initial snapshot remains
compatible; after negotiation the server confirms the visible fleet in
batches. Disable the option and restart to force the compatible path.

The `vehiclelooks` console command sums counters for currently connected
clients. `planned` counts attempts, `flushed` successful writes through the
reliable stream, and `applied` whole revisions acknowledged by the client
state cache. This is not a GPU readback or proof of a paint material. A
missing receipt can cause up to two retries. `expired` is unconfirmed after
the last deadline, not proof that the data was lost. `pending` is the
current backlog. Leaving the world or replacing a car cancels stale work.
Snapshot datagram totals in `perf` exclude this reliable traffic.

## Reliable queue

The `outbox` command reports current and peak **estimated retained bytes**
across live TCP messages and accepted startup snapshots. It also reports
startup bytes alone, maximum delay before writing a message (or finishing
the initial flush), enqueue refusals and startup denials since launch.
These counters do not include allocator, channel, TLS or socket buffers, or
the temporary snapshot being constructed. They are not process memory or
delivery acknowledgements.

The server allows 32 MiB of queued live traffic per session and 512 MiB
in aggregate. File transfers and vehicle details cannot consume the last
quarter of either budget. A single initial snapshot may use up to 160 MiB
and is admitted only within the first half of the total budget. An oversized
join is declined before announcing the player to others. A broken or
overflowed live stream is disconnected so a fresh connection starts from
authoritative state. A reservation is an admission limit, not a bypass of
FIFO order, a guarantee of application or a transaction receipt.

## Reference measurements

These results come from a local test on 10 December 2026. A Windows 11 PC with 20 hardware threads ran the diagnostic server build, two Lua resources and all simulated clients. The clients drove in circles in the same area over loopback. The target was 60 ticks per second.

| Players | Ticks/s | Time under lock per tick | Send time per tick | CPU usage | Memory | Outbound |
| --- | --- | --- | --- | --- | --- | --- |
| 50 | 60 | — | — | 0.26 cores | 40 MB | — |
| 150 | 59.3 | 0.15 ms | 6.3 ms | 1.3 cores | 117 MB | 128 Mbit/s |
| 245 | 58.6 | 0.20 ms | 9.4 ms | 1.9 cores | 43 MB | 243 Mbit/s |
| 280 | 58.5 | 0.25 ms | 10.1 ms | 2.1 cores | 50 MB | 294 Mbit/s |

The 50- and 150-player runs used an earlier message queue that allocated more memory per player. Loopback timings include work done on the same machine for the receiving clients. These figures are reference points for sizing a test, not guaranteed server capacity.

## Planning bandwidth

The busiest runs used roughly 1 Mbit/s of outbound bandwidth per nearby player. The server sends more frequent updates for nearby active vehicles and fewer updates for distant players. A 60 Hz server can send up to 60 vehicle updates or 20 player updates per second for a given entity. Actual rates depend on distance and activity.

If late ticks persist, compare a quiet session with a busy one, check CPU and upload headroom, then test a lower `tick_hz` after a restart. Lower rates reduce update frequency for everyone. Recheck `perf` under the same conditions before increasing the slot limit.
