# Server performance

Use `perf` in the server console to measure load since the last call. Run it once to start a new interval and again after a representative session. Compare similar player counts and locations: 50 players at one intersection generate more traffic than 50 players spread across the map.

| Metric | What to look for |
| --- | --- |
| Ticks per second | Compare the measured rate with `tick_hz` in `server.cfg`. A 60 Hz target leaves about 16.7 ms per tick. |
| Longest tick and late ticks | Occasional spikes can interrupt movement even when the average rate looks healthy. |
| Time under lock | How long other operations wait for shared game state during a tick. |
| Send time | Use elapsed time to assess the tick budget. Work on different threads can overlap. |
| Datagrams and outbound Mbit/s | Compare with your host's upload capacity. Allow room for other services and peak traffic. |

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
