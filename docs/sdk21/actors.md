# Remote player motion

These behaviors are part of the multiplayer client. Community resources do not
need to stream extra positions or replay actions in a second script. The server
controls whether combat is enabled; animations are not proof of damage.

## What observers see

- A short melee action samples the target more often than ordinary aiming. A
  missing target can be bridged briefly during the same action. Changing
  context, entering a seat, falling, or leaving reach cancels target following.
- A grapple uses the two player roots and a shared horizontal velocity. A third
  player cannot take over a reciprocal pair. The local player is a read-only
  anchor. An actual interaction already running in the game takes precedence.
- A vehicle driver can see a brief predicted knockdown on verified physical
  contact at speed. This local effect sends no hit or damage event. Without a
  replicated fall it expires in 200 ms. Repeated contact does not restart it.
- A remote fall follows the initial velocity when the body becomes ready. A
  local impact suppresses the extra impulse. Entering a vehicle ends the fall,
  even during the approach before a seat ID is known.
- A fall is bounded to eight seconds for a continuously stale state. The
  observer checks for a locally stuck body before starting a new approach.

## Character changes

The optional [character resource](../../resources/character/README.md) publishes a
confirmed appearance to observers. Do not issue your own movement tasks for
the preview or freeze the new player body on a timer. The client waits for the
new body and its actual model before returning control, then rebinds locomotion.
For a custom server, process the ready event and treat the outfit as an opaque
number or string. A new string can include two optional proportions after the
five body fields. Legacy profiles still load.

Damage receipts belong to a continuous life in a mutually visible world. A
server teleport, a dimension change or leaving spectator mode starts a new
position history. A late claim from the previous history cannot confirm damage
in the new one. Do not grant a reward based only on a client animation.

## Limits and test procedure

The protocol carries movement, pose and a target. It does not carry a complete
skeleton, a paired animation clip or the exact animation phase. Limbs, contact
points and ragdoll shapes may differ between clients.

Use two clients in one dimension and an optional third as observer. Repeat with
added network delay and packet loss. Compare both views and server health:

1. Trade short melee actions, grab, move together, disengage, and enter a car.
   Confirm that the observer sees both players release and no late attacks.
2. Drive past a stationary player without contact, then repeat with contact.
   Verify the near miss stays upright and a single impact does not repeat.
3. Have the other player recover and immediately take a passenger seat. Check
   that no prone copy or extra door opening remains.
4. Switch seats, then leave the vehicle and run. Check the observer, the
   passenger and the driver agree on the occupants.

See [vehicle replication](vehicles.md) for driving and tracing.
