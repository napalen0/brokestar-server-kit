# Server cover checks · protocol 21

The server checks player hit reports against host-defined volumes, vehicle bodies and an optional static triangle mesh. You can combine them. The protocol is unchanged, and the server never sends the geometry to players.

## Static geometry

In the server working directory, create a dedicated subdirectory outside `resources` for compiled regions, for example `data/world`. Set this in `server.cfg`:

```ini
world_collision = data/world
```

A single `.bvh` file works too. Without the setting, or with `world_collision = off`, only the existing box and vehicle checks apply. The path is relative to the **process working directory**, not the configuration file. A directory is scanned once, non-recursively, at startup. Use a complete set of up to 512 regions. The optional compiler accepts an array of triangles: three XYZ vertices in metres, nine little-endian float32 values (36 bytes) per triangle, no header or padding. Keep each input below 1 GiB. Only use static, world-space solids that should apply in every dimension. Exclude moving doors, characters, breakable props, visual effects and local-space interiors.

The optional [source tool](../../tools/world_mesh_build.rs) requires Rust 1.85+ and no external crates. Run these commands in the extracted kit. On Windows use `.\world_mesh_build.exe` and `.\brokestar-server.exe`; Linux commands are shown below.

```sh
rustc --edition 2024 -O tools/world_mesh_build.rs
./world_mesh_build plaza.raw data/world/plaza.bvh
./brokestar-server --config server.cfg --check
```

This is the Brokestar BSBVH001 format, not a motion capture BVH. The compiler snaps vertices to a 1/512 m grid and requires a new output file. The kit contains no proprietary map data. Run `--check` on every new set to read the full payload and verify checksums. A missing path, empty directory or corrupt region fails validation. Compare the region list with your export manifest: the server cannot infer missing buildings. Restart after replacing files. Adjacent `.bvh.idx` files are disposable startup caches. The server retains a spatial index and up to 2048 decoded pages, not the entire triangle set. Unreadable pages block intersecting checks and trigger a diagnostic.

Validate a clear passage, a solid wall and a route across a region boundary. Geometry only affects server confirmation of player hits; it does not drive player movement, vehicle physics or dynamic occlusion.

## Defining map volumes

In the server's `server.cfg`, add one `hit_blocker = minX,minY,minZ,maxX,maxY,maxZ` line for each solid section. Each box is axis-aligned and applies to all dimensions. The coordinates are finite world coordinates in metres, strictly between −1,000,000 and 1,000,000. Each minimum must be smaller than its maximum.

```ini
hit_blocker = 100,200,5,101,210,9
hit_blocker = 100,215,5,101,225,9
```

These are two sections of wall with an opening between Y=210 and Y=215. At height Z=6, the segment from (90,205,6) to (110,205,6) crosses the first wall. Moving both endpoints to Y=212 puts the segment through the opening. Use separate boxes around passages. Touching only an edge or ending on a face does not count as crossing the volume.

Run `./brokestar-server --config server.cfg --check` before restarting. Test the opening and both solid sections with two clients in your local session. Remove the corresponding lines and restart to remove static blockers.

## Vehicle bodies

The server also checks the lower central body of selected road vehicles visible in the player's dimension. This is separate from the boxes above and needs no map entry. The estimate follows the vehicle's heading and excludes both participants' vehicles. It ignores small, unknown, two-wheeled, air and water models, wrecks, strongly tilted vehicles and stale actively controlled vehicles. Fast motion or rotation reduces or disables this approximation. An unowned parked car retains its last server position.

The check uses player positions and a rewound target position, not a camera ray, exact body mesh or a history of each vehicle's transforms. It does not change rendering, movement collisions or the public client protocol.
