-- Read-only world map scan for the wiki (v2: all pasture zones, out to the Cow Town bridge).
-- Rays straight down record colour + height per cell; also lists area folders and landmark models.
-- Output: cowhub/dumps/wiki_map2.bin and wiki_map2.json
local HttpService = game:GetService("HttpService")
local terrain = workspace.Terrain
local X0, X1, Z0, Z1, STEP = -960, 720, -80, 1160, 4
local W = math.floor((X1 - X0) / STEP)
local H = math.floor((Z1 - Z0) / STEP)
local params = RaycastParams.new()
params.FilterType = Enum.RaycastFilterType.Exclude
local ignore = {}
for _, p in game:GetService("Players"):GetPlayers() do
	if p.Character then table.insert(ignore, p.Character) end
end
params.FilterDescendantsInstances = ignore

local buf = buffer.create(W * H * 5)
local o = 0
for zi = 0, H - 1 do
	local z = Z0 + (zi + 0.5) * STEP
	for xi = 0, W - 1 do
		local x = X0 + (xi + 0.5) * STEP
		local hit = workspace:Raycast(Vector3.new(x, 1400, z), Vector3.new(0, -1300, 0), params)
		local c, y = Color3.new(0, 0, 0), 0
		if hit then
			y = hit.Position.Y
			if hit.Instance == terrain then
				local ok, mc = pcall(function() return terrain:GetMaterialColor(hit.Material) end)
				c = ok and mc or Color3.fromRGB(110, 140, 80)
				if hit.Material == Enum.Material.Water then c = Color3.fromRGB(70, 130, 180) end
			else
				c = hit.Instance.Color
			end
			local shade = 0.72 + 0.28 * math.clamp(hit.Normal.Y, 0, 1)
			c = Color3.new(c.R * shade, c.G * shade, c.B * shade)
		end
		buffer.writeu8(buf, o, math.round(c.R * 255))
		buffer.writeu8(buf, o + 1, math.round(c.G * 255))
		buffer.writeu8(buf, o + 2, math.round(c.B * 255))
		buffer.writei16(buf, o + 3, math.clamp(math.round(y), -32000, 32000))
		o += 5
	end
	if zi % 5 == 0 then task.wait() end
end
writefile("cowhub/dumps/wiki_map2.bin", buffer.tostring(buf))

local ZONES = { "HomeMeadow", "CloverCreek", "FishermansForest", "SouthPastures", "AppleOrchard", "MountainsideMeadow", "GoldenHill" }
local WANT = { "Barn", "FishermansHouse", "SlyMoon", "Well", "Catapult", "Stone Cow Head", "StoneCowHead", "HayPen", "Blacksmith", "Forge",
	"Dock", "Maisy", "Clover", "Signpost", "Mill", "Windmill", "Caravan", "Bridge", "Gate", "Sign", "Orchard", "Pen", "Trough", "Mine", "Cave" }
local areas, marks, seen = {}, {}, {}
local function inside(p) return p.X > X0 and p.X < X1 and p.Z > Z0 and p.Z < Z1 end
for _, d in workspace:GetDescendants() do
	if d:IsA("Model") or d:IsA("Folder") then
		for _, z in ZONES do
			if d.Name == z or string.find(d.Name, z, 1, true) == 1 then
				local ok, cf, size = pcall(function() return d:GetBoundingBox() end)
				if ok and d:IsA("Model") and inside(cf.Position) then
					table.insert(areas, { z, d.Name, math.round(cf.X), math.round(cf.Z), math.round(size.X), math.round(size.Z), d:GetFullName() })
				elseif d:IsA("Folder") then
					table.insert(areas, { z, d.Name, 0, 0, 0, 0, d:GetFullName(), #d:GetChildren() })
				end
				break
			end
		end
		if d:IsA("Model") then
			for _, w in WANT do
				if string.find(d.Name, w, 1, true) then
					local ok, piv = pcall(function() return d:GetPivot().Position end)
					local key = d.Name .. math.round(piv.X / 20) .. math.round(piv.Z / 20)
					if ok and inside(piv) and not seen[key] then
						seen[key] = true
						table.insert(marks, { d.Name, math.round(piv.X), math.round(piv.Z), d:GetFullName() })
					end
					break
				end
			end
		end
	end
end
writefile("cowhub/dumps/wiki_map2.json", HttpService:JSONEncode({ X0 = X0, X1 = X1, Z0 = Z0, Z1 = Z1, Step = STEP, W = W, H = H, Areas = areas, Marks = marks }))
print("[WikiMap2] " .. W .. "x" .. H .. " areas=" .. #areas .. " marks=" .. #marks)
