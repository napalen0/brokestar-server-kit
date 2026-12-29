# Private SQL for server resources

Server Lua, JavaScript and Wasm entries in **one resource** use the same SQLite database. Each manifest name gets its own database. Client scripts cannot open it. This API is independent of the accounts database and of `storage`, even when `storage` uses PostgreSQL.

## Example: record a delivery

Create tables at script load. Use a persistent account identifier supplied by the server, not a session ID. Bind values with `?` and pass a dense array in placeholder order. Never accept SQL or table names from a client.

```lua
sql.execute("CREATE TABLE IF NOT EXISTS deliveries (id TEXT PRIMARY KEY, owner TEXT NOT NULL, note TEXT)")
sql.execute("CREATE TABLE IF NOT EXISTS delivery_log (delivery TEXT NOT NULL REFERENCES deliveries(id), status TEXT NOT NULL)")

local function finish(id, owner, note)
    return sql.transaction({
        {sql = "INSERT INTO deliveries VALUES (?, ?, ?)", params = {id, owner, note or sql.NULL}},
        {sql = "INSERT INTO delivery_log VALUES (?, ?)", params = {id, "done"}}
    })
end

local function latest(owner)
    return sql.query("SELECT id, note FROM deliveries WHERE owner=? ORDER BY rowid DESC LIMIT 10", {owner})
end
```

A duplicate delivery ID raises an error and rolls back both writes. Use `pcall(finish, id, owner, note)` in Lua or `try/catch` in JavaScript if the caller needs to recover. A successful statement affecting zero rows is still a success: use SQL constraints when an unmet condition must cancel the whole batch.

JavaScript in the same resource can read the tables created by Lua:

```js
function recent(owner) {
    return sql.query("SELECT id, note FROM deliveries WHERE owner=? ORDER BY rowid DESC LIMIT 10", [owner]);
}
```

Wasm uses [the standard bs.call bridge](README.md#webassembly). An example request is `["sql.query","SELECT note FROM deliveries WHERE id=?",["delivery-42"]]`. A result is `[{"note":null}]` or `[]` when no row matches.

## Contract

| Call | Result |
| --- | --- |
| `sql.execute(statement, params?)` | One write or schema statement. Returns the number of row changes, including cascades. |
| `sql.query(statement, params?)` | One read-only query. Returns rows keyed by unique column names. Give expressions and joined columns distinct aliases. |
| `sql.transaction([{sql, params?}, ...])` | Executes 1–32 writes, in order, and returns their total changes on commit. An error rolls back all writes. |

Use UTF-8 strings, finite numbers, booleans (stored as 0 or 1), and `sql.NULL` in Lua or `null` in JS/Wasm. An SQL NULL in a returned row uses the same sentinel. Convert binary results using `hex(column)`. Store exact long identifiers as TEXT to avoid JavaScript number rounding.

Table and index operations, parameterized reads/writes, common aggregate, text and date functions are available. No caller-supplied paths, other databases, user-managed transaction statements, PRAGMAs, virtual tables, extension loading or triggers. Foreign keys are enforced. Use `sql.query` for results: writes with `RETURNING` are rejected.

## Limits and persistence

- Each resource opens its database on first use. Configuration checks use memory only. Normal operation creates `<BROKESTAR_RESOURCE_STORAGE>.sql/r-<hash>.sqlite3`; by default the directory is `data/resource-storage.sqlite3.sql`. The hash is the lowercase BLAKE3 hex digest of the exact manifest name. Keep the directory private and include it in server backups. Renaming a resource creates a separate database.
- Limit: 16 MiB per database. Each statement allows 4096 UTF-8 bytes, at most eight semicolon characters, 64 parameters and 32 columns. Each call accepts up to 64 KiB of SQL and bound data combined.
- Queries return at most 256 rows and use a 48 KiB result budget including column names and overhead. Guest messages also have a 64 KiB JSON limit. Use indexed lookups, explicit columns and `LIMIT`; over-budget results raise errors instead of returning partial data.
- The script thread performs calls synchronously. Each call, including an entire transaction, has a SQLite progress budget of approximately 100,000 VM instructions or 25 ms, whichever comes first, further limited by the enclosing callback deadline. This is a cooperative execution check, not a hard bound on disk I/O. Lock contention waits up to 5 ms.
