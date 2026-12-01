-- Read-only wiki probe. Applies each coat to an unparented clone of the local cow using the
-- game's own CosmeticAppearance (same path as the Barn Book preview) and records part colours,
-- then evaluates the game's own formula functions. Output: cowhub/dumps/wiki_probe.json
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local Shared = game:GetService("ReplicatedStorage").CowGame.Shared
local function req(n)
	local ok, m = pcall(require, Shared:FindFirstChild(n))
	return ok and m or nil
end
local function hex(c)
	return string.format("#%02x%02x%02x", math.round(c.R * 255), math.round(c.G * 255), math.round(c.B * 255))
end
local out = { Errors = {}, Coats = {}, Formulas = {} }

-- ---------- coat colours ----------
local CosmeticConfig, CosmeticAppearance = req("CosmeticConfig"), req("CosmeticAppearance")
local char = Players.LocalPlayer.Character
if CosmeticConfig and CosmeticAppearance and char then
	local wasArch = char.Archivable
	char.Archivable = true
	local cow = char:Clone()
	char.Archivable = wasArch
	for _, d in cow:GetDescendants() do
		if d:IsA("LuaSourceContainer") or d:IsA("Sound") or d:IsA("ParticleEmitter") then d:Destroy() end
	end
	local root = cow:FindFirstChild("HumanoidRootPart") or cow.PrimaryPart
	pcall(CosmeticAppearance.CaptureBase, cow)
	local baseSet = {}
	for _, d in cow:GetDescendants() do
		if d:IsA("BasePart") then baseSet[d] = true end
	end
	local NAMED = { Torso = "Torso", Head = "Head", Legs = "FrontLeftLeg", Ears = "LeftEar", Muzzle = "Muzzle",
		Tail = "Tail", Hooves = "FrontLeftLegHoof", Udder = "Udder" }
	local defaults = CosmeticConfig.Defaults or {}
	local W = CosmeticConfig.Wardrobe
	local n = 0
	for id, def in CosmeticConfig.Definitions do
		if def.Slot ~= "Coat" or def.HiddenFromIndex or def.Disabled then continue end
		local eq = table.clone(defaults)
		eq.Coat = id
		pcall(function()
			if W and W.Classify and W.Select then W.Select(eq, W.Classify(id), id) end
		end)
		local ok, err = pcall(CosmeticAppearance.Apply, cow, root, eq, nil)
		if not ok then
			out.Errors["coat:" .. id] = tostring(err)
			continue
		end
		local rec = { Parts = {}, Extra = {} }
		for key, name in NAMED do
			local p = cow:FindFirstChild(name, true)
			if p and p:IsA("BasePart") and p.Transparency < 0.95 then rec.Parts[key] = hex(p.Color) end
		end
		local weights = {}
		for _, d in cow:GetDescendants() do
			if d:IsA("BasePart") and not baseSet[d] and d.Transparency < 0.9 then
				local h = hex(d.Color)
				weights[h] = (weights[h] or 0) + d.Size.X * d.Size.Y * d.Size.Z
			end
		end
		local list = {}
		for h, w in weights do table.insert(list, { h, w }) end
		table.sort(list, function(a, b) return a[2] > b[2] end)
		for i = 1, math.min(6, #list) do rec.Extra[i] = list[i][1] end
		out.Coats[id] = rec
		n += 1
		if n % 8 == 0 then task.wait() end
	end
	cow:Destroy()
else
	out.Errors.coats = "missing CosmeticConfig/CosmeticAppearance/character"
end

-- ---------- formulas ----------
local F = out.Formulas
local function try(name, fn)
	local ok, v = pcall(fn)
	if ok then F[name] = v else out.Errors[name] = tostring(v) end
end
local Config, Weekend = req("Config"), req("WeekendEvent")
local weekday = os.time()
if Weekend then
	for i = 0, 7 do
		if not Weekend.Active(weekday + i * 86400) then weekday += i * 86400 break end
	end
end
try("WeekendDays", function()
	local days, names = {}, { "Thu", "Fri", "Sat", "Sun", "Mon", "Tue", "Wed" }
	for d = 0, 6 do days[names[d + 1]] = Weekend.Active(d * 86400 + 3600) end
	return days
end)
try("WeekendNow", function() return Weekend.Active() end)
try("Rebirth", function()
	local r = {}
	for i = 0, 25 do
		r[i + 1] = { i, Config.GetRebirthRequirement(i, weekday, 0), Config.GetRebirthMultiplier(i, {}) }
	end
	return r
end)
try("RebirthOutcome", function() return { Config.GetRebirthOutcome(5, 1e12, 0) } end)
local Up = req("UpgradeConfig")
try("Upgrades", function()
	local r = {}
	for _, id in Up.Order do
		local d = Up.Definitions[id]
		local total = 0
		for l = 0, d.MaxLevel - 1 do total += Up.GetCost(id, l) or 0 end
		r[id] = { Max = d.MaxLevel, First = Up.GetCost(id, 0), Total = total, AtMax = Up.GetEffect(id, d.MaxLevel) }
	end
	return r
end)
try("UpgradeDerivedMax", function()
	return Up.GetDerived({ BitePower = 25, ChewSpeed = 15, HoofSpeed = 20, Stamina = 16, Rumen = 10, ToughHide = 16 })
end)
local Aura = req("AuraConfig")
try("Auras", function()
	local r = {}
	for id, def in Aura.Definitions do
		if def.Disabled then continue end
		local e = { Required = def.RequiredRebirths, Levels = {} }
		for l = 1, def.MaxLevel do
			e.Levels[l] = { None = Aura.GetLevelEffect(id, l, nil) }
			for _, b in (Aura.Branches[id] or {}) do e.Levels[l][b] = Aura.GetLevelEffect(id, l, b) end
		end
		r[id] = e
	end
	return r
end)
try("AuraSlots", function() return { Aura.GetSlots(1), Aura.GetSlots(5) } end)
local PU = req("FieldRaidPowerups")
try("Powerups", function()
	local r = {}
	for _, id in PU.Order do r[id] = { L0 = PU.Stats(id, 0), L50 = PU.Stats(id, 50), L99 = PU.Stats(id, 99) } end
	r._XPForLevel = {}
	for _, l in { 1, 10, 25, 50, 75, 99 } do
		local lo, hi = 0, PU.MaxXP
		while lo < hi do
			local mid = (lo + hi) // 2
			if PU.Level(mid) >= l then hi = mid else lo = mid + 1 end
		end
		r._XPForLevel[tostring(l)] = lo
	end
	r._FoodXP = { Normal = PU.FoodXP(1, false), Ripe = PU.FoodXP(1, true) }
	return r
end)
local Cat = req("FieldRaidCatalog")
try("RaidEntry", function()
	return { R9 = Cat.Eligible({ Rebirths = 9 }), R10 = Cat.Eligible({ Rebirths = 10 }) }
end)
try("RipeBonus", function()
	local r = {}
	for _, reb in { 10, 15, 18, 20, 22, 25 } do
		r[tostring(reb)] = { Cat.RipeBonus(1, reb), Cat.RipeBonus(5, reb), Cat.RipeBonus(10, reb) }
	end
	return r
end)
local Cav = req("CavernConfig")
try("BiteStrength", function()
	return { Start = Cav.GetBiteStrength({ UpgradeLevels = {}, Rebirths = 0 }),
		R2Bite10 = Cav.GetBiteStrength({ UpgradeLevels = { BitePower = 10 }, Rebirths = 2 }) }
end)
local MB = req("MooBucksRules")
try("MooBucks", function()
	return { DailyR0S1 = MB.Amount("Daily", 0, 1), DailyR14S51 = MB.Amount("Daily", 14, 51),
		TimedR0S1 = MB.Amount("Timed", 0, 1), TimedR20S5 = MB.Amount("Timed", 20, 5), DailyVip = MB.Amount("Daily", 0, 1, true) }
end)
local LS = req("LuckySkiesRules")
try("LuckySkies", function() return LS.Window(workspace:GetServerTimeNow()) end)
local CL = req("CollectionLuckRules")
try("Pity", function()
	local prog = function(earned) return { Found = { X = false }, Earned = earned, Total = 18, Complete = false } end
	return { Mythic17 = CL.Multiplier("X", "Mythic", prog(17), { SuperRare = 6 }),
		SR17Caravan = CL.Multiplier("X", "Super Rare", prog(17), { SuperRare = 6 }),
		SR17Std = CL.Multiplier("X", "Super Rare", prog(17), nil), Rare17 = CL.Multiplier("X", "Rare", prog(17), nil) }
end)
local PI = req("ProgressionItems")
try("ProgressionItems", function()
	local r = {}
	for k, v in PI do if type(v) ~= "function" then r[k] = v end end
	return r
end)
try("ServerNow", function() return workspace:GetServerTimeNow() end)
try("PlaceVersion", function() return game.PlaceVersion end)

local function clean(v, seen)
	local t = typeof(v)
	if t == "Color3" then return hex(v) end
	if t == "number" then return if v ~= v or math.abs(v) == math.huge then tostring(v) else v end
	if t == "string" or t == "boolean" then return v end
	if t ~= "table" or seen[v] then return if t == "nil" then nil else tostring(v) end
	seen[v] = true
	local o = {}
	for k, x in v do o[tostring(k)] = clean(x, seen) end
	seen[v] = nil
	return o
end
pcall(function()
	if not isfolder("cowhub") then makefolder("cowhub") end
	if not isfolder("cowhub/dumps") then makefolder("cowhub/dumps") end
end)
writefile("cowhub/dumps/wiki_probe.json", HttpService:JSONEncode(clean(out, {})))
print("[WikiProbe] done")
