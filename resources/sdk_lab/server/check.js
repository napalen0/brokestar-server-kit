"use strict";

events.on("resourceStart", () => log("Try /sdk and /sdk_wasm in chat."));
commands.add("sdk", player => {
    const n = Number(storage.get("calls") ?? "0") + 1;
    storage.set("calls", String(n));
    players.tell(player.id, "Brokestar SDK | JS + storage: " + n);
});
