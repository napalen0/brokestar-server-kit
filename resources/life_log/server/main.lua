events.on("playerDeath", function(p, killer)
    log("death", p.id, killer and killer.id or "unknown")
    players.tell(p.id, "You died.")
end)

events.on("playerRespawn", function(p)
    log("respawn", p.id)
    players.tell(p.id, "Welcome back.")
end)
