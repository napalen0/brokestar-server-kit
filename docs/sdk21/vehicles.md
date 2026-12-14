# Vehicle replication notes (protocol 21)

Brokestar does not run a second authoritative physics engine inside the client. The
server owns the entity, seat reservations, visibility and validated damage; the
owner's game remains the source of physical motion. Other clients drive a local
copy toward the interpolated position and velocity.

## What is synchronized

- Cars, bikes, boats, helicopters and planes use the model kind table.
- Nearby copies receive position, rotation, linear velocity and angular velocity.
  The client uses a short Hermite segment when snapshots are close enough and
  falls back to a bounded extrapolation across a lost packet.
- The owner sends steering, throttle, brake, handbrake, burnout, engine/rpm and
  gear when the game exposes them. Copies write those controls through the
  game's control store, so tyre contact, suspension, wheel rotation, tyre slip,
  smoke and engine audio stay native to the game.
- On the road, small ride-height differences are treated as suspension travel.
  The observer retains part of the local rebound instead of cancelling it on
  every frame. This stops during jumps, contact recovery and hard corrections.
  Steering and engine RPM use time-based smoothing; a gear change applies the
  new RPM immediately. Braking and handbrake input remain immediate.
- Aircraft send yaw, throttle, pitch, roll, brake and landing-gear state. Copies
  infer rotor power from engine status, lift and hover, wake physics before applying
  velocity, and keep three-axis attitude. Planes and helicopters are not forced
  onto the ground; boats retain their own water height and waves.
- A previously powered helicopter can bridge a missing engine sample during a
  controlled descent for up to 600 ms. A destroyed engine cancels the bridge.
  Landing gear retains the last valid control for 350 ms if a sample is absent.
  A new valid gear value wins immediately. Rotor speed is inferred, not a
  measurement of blade position or RPM.
- Server-owned vehicles carry doors, lights, indicators, sirens, dirt, tyres,
  windows, broken doors, engine/body health and trailers. A client reports
  damage to a nearby copy of another player's vehicle; the owner applies
  the bounded loss and the server forwards it to other observers.
- A low-speed impact can be reported when the local vehicle is physically
  touching the remote copy even if the game did not set its damage-source flag.
  The fallback is limited to the confirmed driver, rate-limited, and requires
  a measured body or engine loss.

## Deliberate limits

- The public protocol has no deformation mesh or per-wheel suspension pose.
  Dents are therefore not copied by inventing coordinates or hashes. The game
  renders its own deformation where it owns the collision. The deformation
  repair native is used only for an explicit repair.
- The server does not merge two independent physics worlds. Remote copies are
  softened during a measured contact and released back to authoritative motion;
  pairwise remote copies pass through each other by default to avoid divergent
  impulses. Operators may opt into the existing experimental collision setting
  with BROKESTAR_MP_VEH_PAIRS=on.
- A visual wheel angle or suspension transform that is not exposed by a verified
  game API is left to native simulation. This avoids a guessed native corrupting
  vehicle state.
- Aircraft and boats remain sensitive to game build changes. Run two-player
  tests after a game update. For a drive trace, create the empty file
  `%LOCALAPPDATA%\Brokestar\mp-trace.on` and remove it when finished.

Use two clients. Compare owner and observer around a stop, hard brake, side
impact, kerb, ramp jump, helicopter hover, descent and landing-gear transitions.
Repeat with short packet drops and verify the gear does not flicker. Look for
`multiplayer: trace v` in the observer log. For a player on foot, see
[remote player motion](actors.md).
