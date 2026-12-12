# Server performance

## Measured 2026-12-10

`brokestar-server` (diag build) on the development PC (Windows 11, 20 threads), bots from `brokestar-agent bot`
on the same PC over loopback, every bot driving in circles **in one place** (each sees all the others: the
worst case for the interest management), 60 ticks a second, two Lua resources running.

| players | ticks/s | under the state's lock, per tick | sending, per tick (wall) | server CPU | memory | out |
|---|---|---|---|---|---|---|
| 50 | 60 | — | — | 0.26 core | 40 MB (old outbox) | — |
| 150 | 59.3 | 0.15 ms | 6.3 ms | 1.3 cores | 117 MB (old outbox) | 128 Mbit/s |
| 245 | 58.6 | 0.20 ms | 9.4 ms | 1.9 cores | 43 MB | 243 Mbit/s |
| 280 | 58.5 | 0.25 ms | 10.1 ms | 2.1 cores | 50 MB | 294 Mbit/s |

About 1 Mbit/s down per player at 60 Hz with everybody near; far players cost far less (8 nearest at 60 Hz, the
next 16 at 15 Hz, the rest within 350 m at 5 Hz, everybody else once a second).

Most of the CPU is handing datagrams to the socket: on Windows loopback a `send_to` costs ~30 µs here because the
delivery to the receiving bot is charged to the sender; to a real network card it is a few µs. The same tick work in
a hot loop is ~2.5× cheaper than paced at 60 Hz on this desktop (cold caches, the clock lowered between ticks), so a
server CPU kept at its clock does better than the table.

## What changed that night

- The tick takes what it needs under the lock (0.1–0.3 ms) and selects, encodes and sends **without** it, on up to
  4 threads from 48 players on (`send_threads`). Before, all of it was under the lock: ~13 ms of a 16.7 ms tick at
  150 players, with the UDP thread (the players' states) waiting on it.
- `select` (who sees whom, at what rate) hashes the server's ids with a multiplicative hash instead of SipHash:
  1.9 → 1.0 ms per tick at 150 (hot).
- A vehicle's look (plate, parts) was checked against each player with a scan; now a binary search.
- A player's outbox was `sync_channel(4024)`, which allocates its whole buffer at once: ~0.6 MB a player with
  nothing queued (188 MB at 250). It is now an unbounded channel with a count: 43 MB at 245.
- Hellos in progress at once: 64 → 256 (250 bots at once lost 5 at 64). One address still holds at most
  `pending_per_ip` of them.

## Console

`perf` prints the tick's time since the last `perf`: ticks per second, time under the lock, sending (wall and the
threads' time split into making datagrams and the sockets), the longest tick, late ticks, datagrams and Mbit/s out.

## Next, when needed

- One datagram per player per tick carrying both the players' and the vehicles' snapshots (now two): halves the
  sends. A protocol change (every client updates), so not done without a release.
- Two threads per player (reader, writer): 560 threads at 280 players. Fine at these sizes; an event loop
  (epoll / IOCP) for the TCP side would take it to one thread per core.
- `select` still builds a map per viewer; a per-tick layout of groups shared by all viewers would make it a pass
  over distances.
