-- Read-only geometry probe for the wiki. Puts a local-only clone of your cow in a hidden WorldModel
-- (same rest-pose setup as the game's CosmeticPreview), applies each accessory and coat mod with the game's own
-- CosmeticAppearance, and records every visible part. Nothing replicates. Output: cowhub/dumps/wiki_geo3z.json
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local Shared = game:GetService("ReplicatedStorage").CowGame.Shared
local CosmeticConfig = require(Shared.CosmeticConfig)
local CosmeticAppearance = require(Shared.CosmeticAppearance)

local function r3(n) return math.round(n * 1000) / 1000 end
local function hex(c)
	return string.format("%02x%02x%02x", math.round(c.R * 255), math.round(c.G * 255), math.round(c.B * 255))
end

local char = Players.LocalPlayer.Character
local was = char.Archivable
char.Archivable = true
local cow = char:Clone()
char.Archivable = was
cow.Name = "WikiProbeCow"
cow:SetAttribute("CowVisualGrowthScale", nil)
cow:SetAttribute("CowVisualGrowthCameraOffset", nil)
-- same rest-pose reset as the game's CosmeticPreview
for _, d in cow:GetDescendants() do
	if d:IsA("LuaSourceContainer") or d:IsA("Sound") or d:IsA("BillboardGui") or d:IsA("SurfaceGui") or d:IsA("ProximityPrompt")
		or d:IsA("ParticleEmitter") or d:IsA("Beam") or d:IsA("Trail") then
		d:Destroy()
	elseif d:IsA("BasePart") then
		local sz = d:GetAttribute("CowCosmeticBaseSize") or d:GetAttribute("CowGrowthRestSize")
		if typeof(sz) == "Vector3" then d.Size = sz end
	elseif d:IsA("Motor6D") then
		local c0, c1 = d:GetAttribute("CowCosmeticBaseC0"), d:GetAttribute("CowCosmeticBaseC1")
		if typeof(c0) == "CFrame" then d.C0 = c0 end
		if typeof(c1) == "CFrame" then d.C1 = c1 end
		d.Transform = CFrame.identity
	end
end
local gui = Instance.new("ScreenGui")
gui.Name = "WikiProbeGui"
gui.Enabled = false
local vpf = Instance.new("ViewportFrame")
vpf.Parent = gui
local world = Instance.new("WorldModel")
world.Parent = vpf
gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
local root = cow:FindFirstChild("HumanoidRootPart")
cow.PrimaryPart = root
cow.Parent = world
cow:PivotTo(CFrame.identity)
CosmeticAppearance.CaptureBase(cow)

local geoIndex, geos = {}, {}
local function geoKey(p)
	local cf = root.CFrame:ToObjectSpace(p.CFrame)
	local x, y, z, a, b, c, d, e, f, g, h, i = cf:GetComponents()
	local shape, meshType, meshScale, meshId = p.ClassName, nil, nil, nil
	if p:IsA("Part") then shape = p.Shape.Name end
	if p:IsA("MeshPart") then meshId = p.MeshId end
	local sm = p:FindFirstChildOfClass("SpecialMesh")
	if sm then
		meshType = sm.MeshType.Name
		meshScale = { r3(sm.Scale.X), r3(sm.Scale.Y), r3(sm.Scale.Z), r3(sm.Offset.X), r3(sm.Offset.Y), r3(sm.Offset.Z) }
		if sm.MeshType == Enum.MeshType.FileMesh then meshId = sm.MeshId end
	end
	local rec = { p.Name, shape, { r3(p.Size.X), r3(p.Size.Y), r3(p.Size.Z) },
		{ r3(x), r3(y), r3(z), r3(a), r3(b), r3(c), r3(d), r3(e), r3(f), r3(g), r3(h), r3(i) }, meshType or "", meshScale or 0, meshId or "" }
	local key = HttpService:JSONEncode(rec)
	local idx = geoIndex[key]
	if not idx then
		table.insert(geos, rec)
		idx = #geos
		geoIndex[key] = idx
	end
	return idx
end

local textures = {}
local function capture()
	local parts = {}
	for _, p in cow:GetDescendants() do
		if p:IsA("BasePart") and p.Transparency < 0.98 and p ~= root then
			local entry = { geoKey(p), hex(p.Color), r3(p.Transparency), p.Material.Name }
			local decals = {}
			for _, dcl in p:GetChildren() do
				if (dcl:IsA("Decal") or dcl:IsA("Texture")) and dcl.Transparency < 0.98 then
					local tex = dcl.Texture
					if tex ~= "" then
						textures[tex] = true
						table.insert(decals, { dcl.Face.Name, tex, hex(dcl.Color3), r3(dcl.Transparency),
							dcl:IsA("Texture") and r3(dcl.StudsPerTileU) or 0, dcl:IsA("Texture") and r3(dcl.StudsPerTileV) or 0, dcl.ZIndex })
					end
				end
			end
			if #decals > 0 then entry[5] = decals end
			if p:IsA("MeshPart") and p.TextureID ~= "" then
				textures[p.TextureID] = true
				entry[6] = p.TextureID
			end
			table.insert(parts, entry)
		end
	end
	return parts
end

local out = { Geo = geos, Coats = {}, Errors = {}, Textures = {}, Base = nil }
local defaults = CosmeticConfig.Defaults or {}
local W = CosmeticConfig.Wardrobe
out.Base = capture()
local n = 0
local function shoot(key, eq, mods)
	local ok, err = pcall(CosmeticAppearance.Apply, cow, root, eq, mods)
	if not ok then
		out.Errors[key] = tostring(err)
		return
	end
	for _, d in cow:GetDescendants() do
		if d:IsA("Motor6D") then d.Transform = CFrame.identity end
	end
	task.wait()
	out.Coats[key] = capture()
	n += 1
end
local function loadout(id, slot)
	local eq = table.clone(defaults)
	eq.Coat = "ClassicCoat"
	local placed = pcall(function()
		if W and W.Classify and W.Select then W.Select(eq, W.Classify(id), id) else error("no wardrobe") end
	end)
	if not placed then eq[slot] = id end
	return eq
end
-- accessories on a Classic cow
local GEO_SLOTS = { Headwear = true, Horns = true, Hooves = true, Bell = true, CoatDetail = true, Pin = true }
for id, def in CosmeticConfig.Definitions do
	if not GEO_SLOTS[def.Slot] or def.HiddenFromIndex or def.Disabled then continue end
	shoot("acc:" .. id, loadout(id, def.Slot), nil)
end
-- coat mods (e.g. Spots) on each coat they apply to
for modId, mod in CosmeticConfig.CoatMods or {} do
	for _, coatId in mod.Coats or {} do
		local eq = loadout(coatId, "Coat")
		eq.Coat = coatId
		shoot("mod:" .. modId .. ":" .. coatId, eq, { [modId] = true })
	end
end
for t in textures do table.insert(out.Textures, t) end
cow:Destroy()
gui:Destroy()
pcall(function()
	if not isfolder("cowhub") then makefolder("cowhub") end
	if not isfolder("cowhub/dumps") then makefolder("cowhub/dumps") end
end)
writefile("cowhub/dumps/wiki_geo3z.json", HttpService:JSONEncode(out))
print("[WikiGeo] coats=" .. n .. " geos=" .. #geos .. " textures=" .. #out.Textures)
