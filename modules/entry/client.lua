local admitted, pending = false, false
local title, stats
local function update()
    if not admitted then
        if not pending and not ui.ready() and me().id > 0 then pending = ui.open("login.html") end
        return
    end
    local s, p = session.info(), me()
    hud.set(title, {text=s.name})
    hud.set(stats, {text=string.format("%d/%d   ·   %d ms   ·   %d km/h",s.online,s.capacity,s.ping,math.floor(p.speed*3.6))})
end
events.on("ui:ready", function() ui.send("entry:name", session.info().name) end)
events.on("ui:result", function() pending=false end)
events.on("ui:message",function(topic, text)
    if not admitted and topic=="entry:join" and text=="go" then events.emit_server("entry:join") end
end)
events.on_server("entry:status", function(result)
    if admitted then return end
    if result ~= "ready" then ui.send("entry:status","denied");return end
    admitted=true
    ui.close()
    hud.rect({x=1480,y=42,w=390,h=96,radius=18,colour=0xe0172028})
    title=hud.text({x=1840,y=56,size=26,align="right",colour=0xff87ebd1})
    stats=hud.text({x=1840,y=94,size=18,align="right"})
    update()
end)
timers.every(500,update)
