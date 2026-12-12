events.on("playerJoin", function(p)
  players.tell(p.id, "Welcome, " .. p.name .. "! Type /online to see who's here.")
end)

commands.add("online", function(p)
  local names = {}
  for _, q in ipairs(players.all()) do names[#names + 1] = q.name end
  players.tell(p.id, #names .. " online: " .. table.concat(names, ", "))
end)
