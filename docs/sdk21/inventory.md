# Server inventory

Each resource owns its item definitions, inventory contents and capacity settings. Lua, JavaScript and Wasm entries within that resource share them. Owners are stable strings you choose on the server, for example `account:51`, `citizen:17` or `locker:5`. Derive the sender from the authenticated player; a player session ID may be reused. Check access and proximity before allowing a player to open or move goods from a locker.

## Example: collect a bottle from a stocked locker

```lua
assert(inventory.define("water", 500, 10))  -- grams per bottle, bottles per slot

commands.add("collect", function(player)
    if not player.account or not players.allowed(player.id, "locker.collect") then return end
    local owner = "account:" .. player.account
    local ok = inventory.transfer("locker:5", owner, "water", 1, "cold")
    players.tell(player.id, ok and "Collected cold water" or "Out of stock or bag full")
end)
```

In the same resource's server-side restocking logic, call `inventory.add("locker:5", "water", 5, "cold")` once per delivery and check the returned boolean. Avoid adding stock unconditionally on each restart. A transfer checks stock, weight and slots in one SQLite write transaction. If a check fails it returns `false` and neither side changes. A separate remove followed by add does not have this guarantee.

## API

Each method below has the `inventory.` prefix. JavaScript uses the same names; a Wasm `bs.call` request looks like `["inventory.count","locker:5","water","cold"]`.

| Method | Result |
| --- | --- |
| `define(item, grams, stack)` | Register an item or confirm an identical definition. Changing a definition while anyone holds that item returns `false`. |
| `set_limits(owner, grams, slots)` | Set maximum weight and slot count. Returns `false` if current contents exceed the proposed limits. Defaults: 30,000 grams and 32 slots. |
| `add(owner, item, quantity[, metadata])` | Add all requested units or none. |
| `remove(owner, item, quantity[, metadata])` | Remove exactly that quantity and variant or none. |
| `transfer(from, to, item, quantity[, metadata])` | Move all requested units between distinct owners, preserving the variant. |
| `count(owner, item[, metadata])` | Total units across all variants if metadata is omitted. Pass `""` to count just the untagged variant. |
| `list(owner)` | Array of stacks ordered by item and metadata. Each has `item`, `metadata`, `count`, `weight` (grams per unit), `stack` (maximum units per slot). |
| `status(owner)` | Object with `weight` (total grams), `slots` (occupied), `max_weight`, `max_slots`. |
| `clear(owner)` | Empty one inventory, keeping its capacity settings. |

Writes return `true` on success and `false` for rejected operations, including unknown items, insufficient stock or capacity and quota exhaustion. Invalid arguments and database failures raise script errors. Operations are synchronous; use request handlers rather than polling every frame.

- Item and owner keys must be nonblank UTF-8 strings of at most 64 and 128 bytes respectively. Metadata is UTF-8 text up to 256 bytes. Control characters are not accepted. Writes default to empty metadata. Two variants with different metadata never share slots.
- A quantity or stack size is an integer from 1 to 1,000,000. Weights are integer grams from 0 to 1,000,000,000. A bag can have 1–64 slots. Stacks pack automatically: 12 identical bottles at 10 per slot use two slots. Array positions are not persistent IDs.
- Each resource can define 1,024 items and store 4,096 owners. An empty inventory with default limits releases its owner entry. To release an empty custom bag, reset its limits to `30000, 32`.

## Persistence

On local disks the inventory and the default key/value store use SQLite WAL with full synchronous commits. Stop the server before making a file copy and include any remaining `-wal` and `-shm` files with their database. Restore matching snapshots together. A SQL operation and an inventory operation are separate commits. The courier example uses a conditional update and only acknowledges a reward when one row actually changed.

The server appends `.inventory.sqlite3` to the resource storage path (default `data/resource-storage.sqlite3.inventory.sqlite3`). It creates the database on first use, including when key/value storage uses PostgreSQL. Back up this file alongside your game data with the server stopped. Renaming a resource selects another namespace. Configuration checks use isolated in-memory inventories.
