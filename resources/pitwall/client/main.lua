local enabled = true
keys.bind("F7", function() ui.open("ui/index.html") end)
events.on("ui:result", function(result)
  if result ~= "on" and result ~= "off" then return end
  enabled = result == "on"
  notify(enabled and "Pitwall / feedback on" or "Pitwall / feedback off")
end)
events.on_server("brokestar:hitConfirmed", function(seq, id, amount, remaining)
  if enabled then notify(("#%d   -%d HP   /   %d%%"):format(id,amount,remaining)) end
end)
