-- Server-owned character profiles. Keep this catalogue in sync with the native studio.
local models = {
  [2] = "ag_beu_player01_m_00", [3] = "ag_beu_player03_m_00",
  [4] = "ag_tss_player01_m_00", [20] = "ag_tss_player02_f_00",
}
-- Additional BEU1 faces share the model; character:look carries the specific ID.
for id = 5, 9 do models[id] = models[2] end
local sessions, accounts, serial = {}, {}, 0
-- Reserved wire/storage slot for old clients. Account cosmetics come from
-- the equipped shop items; this resource publishes only a server number.
local neutral = 1

local function key(p)
  if p.account and p.account > 0 then return "account:" .. p.account end
  if p.identifier and p.identifier ~= "" then return "identity:" .. p.identifier end
  return nil -- A guest gets a new number at each join, never an identity based on their name.
end

-- Item numbers are stable per model family. Never accept game hashes/paths.
local male = {943, 352, 451, 13, 16, 8, 16, 201, 168, 43, 14, 21, 12}
local female = {792, 382, 433, 15, 16, 7, 0, 186, 165, 42, 26, 26, 12}

local function valid(model, outfit)
  if math.type(model) ~= "integer" then return false end
  if model == 0 then return math.type(outfit) == "integer" and outfit == 0 end
  if not models[model] then return false end
  if math.type(outfit) == "integer" then
    -- Retired model IDs in v1/v2 must not become faces. Aliases use v3 only.
    return (model < 5 or model > 9) and outfit >= 1 and outfit <= 256
  end
  if type(outfit) ~= "string" or #outfit > 71 then return false end
  local limits = model == 20 and female or male
  local i = 0
  for token in (outfit .. ":"):gmatch("([^:]*):") do
    i = i + 1
    local n = tonumber(token)
    if math.type(n) ~= "integer" or token ~= tostring(n) then return false end
    if i <= 13 then
      if n < (i <= 4 and 1 or 0) or n > limits[i] then return false end
    elseif i > 20 or n < -5 or n > 10 then return false end
  end
  return i == 13 or i == 18 or i == 20
end

local function canonical(outfit)
  -- Only non-default face controls need the two-field extension.
  if type(outfit) == "string" and outfit:sub(-4) == ":0:0" then
    local _, separators = outfit:gsub(":", "")
    if separators == 19 then return outfit:sub(1, -5) end
  end
  return outfit
end

local function decode(raw)
  if not raw then return end
  -- Do not import legacy palette choices, including those on retired models.
  local model, outfit = raw:match("^v3:(%d+):%d+:([%d:%-]+)$")
  if model then return tonumber(model), outfit end
  model, outfit = raw:match("^v2:(%d+):%d+:(%d+)$")
  if not model then
    -- v1's middle field was user-selected. Never import it as a server number.
    model = raw:match("^v1:(%d+):%d+:%d+$")
    outfit = tonumber(model) == 0 and 0 or 1
  end
  return tonumber(model), tonumber(outfit)
end

local function apply(p, s, model, outfit)
  s.saved = {model, outfit}
  players.set_model(p.id, models[model])
  bags.set_player(p.id, "character:badge", {s.number, neutral})
  bags.set_player(p.id, "character:look", {model, outfit})
  events.emit("character:ready", p.id, model, s.number, neutral, outfit)
end

-- Compare actual selections, not their wire format. A compact outfit and a
-- zero-padded v3 outfit can be the very same purchase.
local function fingerprint(model, outfit)
  local fields = {model}
  if type(outfit) == "number" then
    if model ~= 0 then
      local n = outfit - 1
      for i = 1, 4 do fields[i + 1], n = n % 4 + 1, n // 4 end
    end
  else
    for v in outfit:gmatch("[^:]+") do fields[#fields + 1] = v end
  end
  for i = #fields + 1, 21 do fields[i] = 0 end
  return table.concat(fields, ":")
end

local function on_foot(p, s)
  return (not s.account or p.in_world ~= false) and p.vehicle == 0 and p.health ~= 0
end

local function open(p, s)
  if not on_foot(p, s) or key(p) ~= s.key or s.pending then return end
  if s.account and (p.character_revision ~= s.revision or not s.revision or s.revision % 2 ~= 0) then
    return
  end
  serial = serial + 1
  s.token, s.auto = serial, false
  local pick = s.saved
  events.emit_client(p.id, "character:open", s.token, pick[1], s.number, neutral, s.key ~= nil, pick[2])
end

local function read(s, revision)
  -- Persist the number even if the player leaves or cancels before saving.
  s.number = s.number or storage.number(s.key)
  if not s.account or not revision or revision == 0 then return s.key and storage.get(s.key) end
end

-- A grant is a revision of the account, not of this connection. The master
-- consumes it atomically with the save. Poll one snapshot for all accounts.
local function sync(p, s)
  if p.account ~= s.account then return end
  local r, raw, pending = p.character_revision, p.character_look, s.pending
  if math.type(r) == "integer" and r >= 0 and (not s.revision or r > s.revision)
    and type(raw) == "string" and ((r == 0 and raw == "") or (r > 0 and raw ~= "")) then
    local model, outfit = decode(r == 0 and s.legacy or raw)
    local usable = valid(model, outfit)
    if usable or r == 0 then
      local old = s.revision
      s.legacy, s.revision, s.token, s.pending, s.auto = nil, r, nil, nil, r % 2 == 0
      if usable then
        outfit = canonical(outfit)
        if not s.saved or s.saved[1] ~= model or s.saved[2] ~= outfit then
          apply(p, s, model, outfit)
        end
      else
        s.saved = {0, 0}
        bags.set_player(p.id, "character:badge", {s.number, neutral})
      end
      if pending then
        local committed = r == old + 1 and raw == pending.look
        events.emit_client(p.id, "character:result", pending.token, committed)
      end
    end
  end
  if s.pending and server.now() >= s.pending.until_ms then
    -- Never retry a write on the player's behalf. Retire this token; a late
    -- profile still restores the authoritative outfit via the next snapshot.
    events.emit_client(p.id, "character:result", s.pending.token, false)
    players.tell(p.id, p.lang == "ru" and "Нет подтверждения. Закройте редактор и проверьте /character."
      or "Save not confirmed. Close the editor and check /character.")
    s.pending = nil
  end
  if s.auto then open(p, s) end
end

local function load(id, s)
  if sessions[id] ~= s or s.loaded then return end
  local p = players.get(id)
  if not p then
    timers.after(250, function() load(id, s) end)
    return
  end
  local identity = key(p)
  if identity ~= s.key then s.number, s.key = nil, identity end
  s.account = p.account and p.account > 0 and p.account or nil
  -- Read old local profiles only for free first edits (or while the first
  -- authenticated snapshot is still loading).
  local ok, raw = pcall(read, s, p.character_revision)
  if not ok then
    s.failures = (s.failures or 0) + 1
    if s.failures < 4 then timers.after(500 * s.failures, function() load(id, s) end)
    else log("Character load failed. Check resource storage and quota; retry with /character.") end
    return
  end
  s.loaded = true
  if s.account then
    s.legacy = raw
    accounts[id] = s
    sync(p, s)
    return
  end
  local model, outfit = decode(raw)
  if valid(model, outfit) then
    apply(p, s, model, canonical(outfit))
    return
  end
  -- New player, corrupt save or retired model.
  s.saved = {0, 0}
  bags.set_player(id, "character:badge", {s.number, neutral})
  open(p, s)
end

events.on("playerJoin", function(p)
  local id, s = p.id, {}
  sessions[id], accounts[id] = s, nil
  -- Join can precede the first snapshot with an account or verified identifier.
  timers.after(250, function() load(id, s) end)
end)
events.on("playerLeave", function(p) sessions[p.id], accounts[p.id] = nil, nil end)

timers.every(500, function()
  if not next(accounts) then return end
  for _, p in ipairs(players.all()) do
    local s = accounts[p.id]
    if s then sync(p, s) end
  end
end)

commands.add("character", function(p)
  local s = sessions[p.id]
  if not s or os.time() < (s.next_open or 0) then return end
  s.next_open = os.time() + 3
  if not s.loaded then
    if (s.failures or 0) >= 4 then s.failures = 0; load(p.id, s) end
    return
  end
  if s.account then
    p = players.get(p.id)
    if not p or p.account ~= s.account then return end
    local prior = s.token
    sync(p, s)
    if not s.revision or p.character_revision ~= s.revision or s.pending or s.token ~= prior then return end
    if s.revision % 2 ~= 0 then
      players.tell(p.id, p.lang == "ru" and "Изменить персонажа можно в магазине (G)."
        or "Open the shop (G) to change your character.")
      return
    end
  end
  open(p, s)
end)

events.on_client("character:cancel", function(p, token)
  local s = sessions[p.id]
  if s and s.token == token then s.token = nil end
end)

events.on_client("character:save", function(p, token, model, colour, outfit, ...)
  local s = sessions[p.id]
  if not s or not s.token or token ~= s.token or s.pending then return end
  local function refused()
    events.emit_client(p.id, "character:result", s.token, false)
  end
  if select("#", ...) ~= 0 or math.type(colour) ~= "integer" or colour ~= neutral
    or not valid(model, outfit)
    or not on_foot(p, s) or key(p) ~= s.key then
    return refused()
  end
  outfit = canonical(outfit)
  local fmt = type(outfit) == "string" and "v3:%d:%d:%s" or "v2:%d:%d:%d"
  local encoded = fmt:format(model, neutral, outfit)
  if s.account then
    local current = players.get(p.id)
    if not current or current.account ~= s.account or not on_foot(current, s)
      or not s.revision or current.character_revision ~= s.revision or s.revision % 2 ~= 0 then
      return refused()
    end
    if s.revision > 0 and fingerprint(model, outfit) == fingerprint(s.saved[1], s.saved[2]) then
      players.tell(p.id, p.lang == "ru" and "Облик не изменился. Правка сохранена за вами."
        or "Your look has not changed. You still have your edit.")
      return refused()
    end
    if not pcall(players.save_character, p.id, s.account, s.revision, encoded) then return refused() end
    s.token = nil
    s.pending = {token = token, look = encoded, until_ms = server.now() + 6500}
    return
  end
  if s.key and not pcall(storage.set, s.key, encoded) then
    log("Character save failed. Check the resource database and quota.")
    return refused()
  end
  s.token = nil
  apply(p, s, model, outfit)
  events.emit_client(p.id, "character:result", token, true)
end)
