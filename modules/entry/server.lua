-- Project-owned access: use the transport-verified identity and your own ACL.
-- Never use a nickname, UI callback, or player slot as proof.
local sessions = {}
local function admitted(id)
    local generation = players.generation(id)
    return generation ~= nil and sessions[id] == generation
end

events.on("playerJoin", function(p)
    sessions[p.id] = nil
    players.set_dimension(p.id, 1000000 + p.id)
end)
events.on("playerLeave", function(p) sessions[p.id] = nil end)

events.on_client("entry:join", function(p)
    local generation = players.generation(p.id)
    if not generation then return end
    local current = players.get(p.id)
    if not current or not current.identifier or not players.allowed(p.id, "project.join") then
        events.emit_client(p.id, "entry:status", "denied")
        return
    end
    if not admitted(p.id) then
        if not players.set_dimension(p.id, 0) then return end
        sessions[p.id] = generation
        events.emit("project:ready", p.id, generation)
    end
    events.emit_client(p.id, "entry:status", "ready")
end)

commands.add("myid", function(p)
    if not admitted(p.id) then return end
    players.tell(p.id, "ID: " .. p.id)
end)
