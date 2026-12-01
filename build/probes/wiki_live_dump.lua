-- Read-only: require the game's shared config modules and save their data tables as JSON
-- to cowhub/dumps/wiki_live_<time>.json for the player wiki. Functions and Instances are skipped.
local HttpService = game:GetService("HttpService")
local Shared = game:GetService("ReplicatedStorage"):WaitForChild("CowGame"):WaitForChild("Shared")

local MODULES = {
	"Config", "FoodConfig", "UpgradeConfig", "AuraConfig", "PillarConfig", "MasteryConfig", "HerdConfig",
	"LuckRules", "CollectionLuckRules", "CaravanConfig", "HalloweenConfig", "CavernConfig", "MiningHatConfig",
	"FishingConfig", "RaftingConfig", "RaftingDailyRules", "FishermanDailyRules", "MooBucksRules",
	"CowTownAuctionConfig", "SkinAuctionConfig", "LuckySkiesRules", "BeeHiveRules", "HoneycombRules",
	"BirdNestRules", "PigeonNestRules", "BunnyPenConfig", "CloverQuestConfig", "MoofQuestConfig", "VipConfig",
	"ParkedFeatures", "CosmeticConfig", "CosmeticContent", "FieldRaidConfig", "FieldRaidCatalog",
	"FieldRaidPowerups", "WeekendEvent", "CompanionConfig", "HalloweenCoats", "CaravanCoats", "AuctionCoats",
	"ClosetCoats", "PolarCoats", "FirstPenVisit", "AppleVisual", "CowExpressions", "ProgressionItems",
}

local function hex(c)
	return string.format("#%02x%02x%02x", math.round(c.R * 255), math.round(c.G * 255), math.round(c.B * 255))
end

local function clean(v, depth, seen)
	local t = typeof(v)
	if t == "Color3" then return hex(v) end
	if t == "number" then return if v ~= v or math.abs(v) == math.huge then tostring(v) else v end
	if t == "string" or t == "boolean" then return v end
	if t == "EnumItem" or t == "Vector3" or t == "CFrame" or t == "UDim2" then return tostring(v) end
	if t ~= "table" or depth > 12 or seen[v] then return nil end
	seen[v] = true
	local n, isArray = 0, true
	for k in pairs(v) do
		n += 1
		if type(k) ~= "number" or k ~= math.floor(k) or k < 1 then isArray = false end
	end
	if isArray and n ~= #v then isArray = false end
	local out = {}
	for k, x in pairs(v) do
		local cx = clean(x, depth + 1, seen)
		if cx ~= nil then
			if isArray then out[k] = cx else out[tostring(k)] = cx end
		end
	end
	seen[v] = nil
	return out
end

local result = { DumpedAt = os.time(), PlaceVersion = game.PlaceVersion, JobId = game.JobId, Modules = {}, Errors = {} }
for _, name in MODULES do
	local mod = Shared:FindFirstChild(name)
	if not (mod and mod:IsA("ModuleScript")) then
		result.Errors[name] = "missing"
		continue
	end
	local ok, data = pcall(require, mod)
	if ok then
		result.Modules[name] = clean(data, 0, {})
	else
		result.Errors[name] = tostring(data)
	end
	task.wait()
end

pcall(function()
	if not isfolder("cowhub") then makefolder("cowhub") end
	if not isfolder("cowhub/dumps") then makefolder("cowhub/dumps") end
end)
local path = "cowhub/dumps/wiki_live_" .. os.time() .. ".json"
writefile(path, HttpService:JSONEncode(result))
print("[WikiDump] wrote " .. path .. " placeVersion=" .. tostring(game.PlaceVersion))
