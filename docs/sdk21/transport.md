# Game transport (protocol 21)

Both the agent and the game server must use protocol 21. Keep the game port
open for **both TCP and UDP**. The client does not retry a game connection in
cleartext. Listing a server only proves that its discovery endpoint replied.

- TCP uses TLS 1.3, ALPN `brokestar/21`, with the server's Ed25519 raw public
  key. Login tickets, passwords, chat, script events and downloaded resources
  are sent only after the handshake and server key check.
- UDP uses ChaCha20-Poly1305 for player state, vehicles and proximity voice.
  Every new connection derives separate keys for each direction from the TLS
  exporter. The receiver accepts out-of-order packets within a 128-packet
  window, once each. A new UDP port is learned only from an authenticated
  packet. Overhead is 24 bytes per game datagram (1,224 bytes at most).
- Discovery queries, public directories, HTTP status, server-to-service links
  and local game-to-agent IPC are separate from this encrypted session. The
  game server processes voice and game data in clear inside its process.

## Host configuration

On first launch the server creates `data/server.identity.key` for `server.cfg`
in the working directory. With another config the filename starts with that
config's stem. To select a different private path set `identity_key`, e.g.
`identity_key = data/my-city.key`. Preserve the file across upgrades and
back it up privately. It is not your Keymaster credential. Do not include
it in any downloadable package or resource. Never use `identity_key = off`
on a persistent server: that generates a new identity on every restart.

The server log prints the **public** key when verbose logging is enabled.
Players may authenticate a first connection by obtaining that public key
through a trusted channel and adding a line to the agent's `known-servers`
file before connecting:

```text
play.example.org:7788 <64 hexadecimal characters of the server public key>
```

Use the exact lower-case address passed to the agent. The default agent
directory is `%LOCALAPPDATA%\Brokestar`. Set `BROKESTAR_IDENTITY_DIR` to
choose a separate directory for testing.

Otherwise the agent trusts the first authenticated key it sees for that
address, then refuses changed keys before sending credentials. First use
without a pre-installed pin does not protect against a substituted endpoint.
If a server previously used temporary keys, verify its new public key with
the operator and replace only that server's entry. Never distribute, request
or paste a private key. Changing the server key also changes guest IDs,
which affects server-side saves and permissions tied to them.
