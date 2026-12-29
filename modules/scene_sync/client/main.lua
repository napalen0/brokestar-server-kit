-- Local handles never cross the network. A fresh server snapshot supersedes queued changes.
if not entities or not animations then
    print("scene_sync requires client world support")
    return
end
local wanted, active, byHandle, retry = {}, {}, {}, {}
local failures={}
local function defer(id)
    local n=math.min((failures[id] or 0)+1,5)
    failures[id]=n
    retry[id]=os.time()+math.min(10,2^(n-1))
end
local function sameMount(a,b)
    if not a or not b then return a == b end
    return a.right == b.right and a.forward == b.forward and a.up == b.up
        and a.pitch == b.pitch and a.roll == b.roll and a.yaw == b.yaw
end
local function sync(a, row)
    local h, old = a.handle, a.sent
    local parent = row[10] or 0
    local mounted = parent ~= 0 and row[12] ~= nil and props ~= nil and props.mount ~= nil
    if a.parent and (parent == 0 or a.mounted ~= mounted) then
        props.detach(h)
        if not a.mounted then entities.collision(h, true) end
        a.parent, a.mounted = nil, nil
        old = {}
        a.sent = old
    end
    if parent ~= 0 then
        local anchor = active[parent]
        if not anchor or not anchor.ready or anchor.deleting then return end
        if a.parent ~= anchor.handle or row[11] ~= old[11] or not sameMount(row[12],old[12]) then
            if mounted then
                props.mount(h, anchor.handle, row[11], row[12])
            else
                -- Older clients still follow the bone at its origin, without the pose.
                entities.collision(h, false)
                props.attach(h, anchor.handle, row[11])
            end
            a.parent, a.mounted = anchor.handle, mounted
        end
    end
    if parent==0 and (row[3]~=old[3] or row[4]~=old[4] or row[5]~=old[5]) then
        entities.move(h, row[3], row[4], row[5])
    end
    if not mounted then
        if row[6]~=old[6] then entities.heading(h, row[6]) end
        if row[7]~=old[7] then entities.freeze(h, row[7]) end
        if parent == 0 and row[9] and row[12] and type(row[12].collision) == "boolean"
            and (not old[12] or row[12].collision ~= old[12].collision) then
            entities.collision(h, row[12].collision)
        end
    end
    if not row[9] and row[8]~=old[8] then
        if row[8]=="" then animations.stop(h) else animations.play(h, row[8]) end
    end
    a.sent = row
end
local function refresh()
    for id,a in pairs(active) do
        if not wanted[id] and not a.deleting and pcall(entities.delete, a.handle) then
            a.deleting = true
        end
    end
    for id,row in pairs(wanted) do
        local a = active[id]
        if a and a.ready and not a.deleting and (a.sent ~= row or
                (row[10]~=0 and active[row[10]] and a.parent~=active[row[10]].handle)) then
            if not a.after or os.time() >= a.after then
                pcall(sync, a, row) -- retry after per-second budget refills
            end
        elseif not a and (not retry[id] or retry[id] <= os.time()) then
            local stop = wanted[row[10]] or row
            local create = entities.create_ped
            if row[9] then create=entities.create_object end
            if not create then defer(id) end
            local ok,h = pcall(create, {
                model=row[2], x=stop[3], y=stop[4], z=stop[5], heading=row[6]
            })
            if ok and h then
                active[id]={handle=h,sent={[3]=stop[3],[4]=stop[4],[5]=stop[5],[6]=row[6],[8]=""}}
                byHandle[h]=id
                retry[id]=nil
            elseif create then defer(id)
            end
        end
    end
end
events.on("entity:status", function(h, status)
    local id = byHandle[h]
    if not id then return end
    local a = active[id]
    if status == "ready" then
        a.ready=true
        failures[id]=nil
    elseif status == "error" then
        -- The VM accepted the request but the game could not yet apply it.
        a.sent, a.after = {}, os.time()+2
        return
    elseif status == "deleted" or status == "failed" then
        active[id], byHandle[h]=nil, nil
        if status=="failed" and wanted[id] then defer(id) end
    end
    refresh()
end)
events.on_server("sdk:scene", function(rows)
    local nextView = {}
    for _,row in ipairs(rows) do
        nextView[row[1]]=row
    end
    wanted=nextView
    for id in pairs(failures) do
        if not wanted[id] then retry[id],failures[id]=nil,nil end
    end
    refresh()
end)
timers.every(250, refresh)
events.on("resourceStart", function() events.emit_server("sdk:scene:ready") end)
