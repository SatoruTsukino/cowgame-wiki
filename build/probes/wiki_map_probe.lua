-- Read-only map scan for the wiki's marble quest map. Casts rays straight down over the area around
-- Clover's marbles and records the colour and height of whatever each ray hits, plus a few landmark
-- positions. Output: cowhub/dumps/wiki_map.bin (RGB + height per cell) and wiki_map.json
local HttpService = game:GetService("HttpService")
local terrain = workspace.Terrain
local X0, X1, Z0, Z1, STEP = -780, -60, -60, 1120, 3
local W = math.floor((X1 - X0) / STEP)
local H = math.floor((Z1 - Z0) / STEP)
local params = RaycastParams.new()
params.FilterType = Enum.RaycastFilterType.Exclude
local ignore = {}
for _, p in game:GetService("Players"):GetPlayers() do
	if p.Character then table.insert(ignore, p.Character) end
end
params.FilterDescendantsInstances = ignore
params.IgnoreWater = false

local buf = buffer.create(W * H * 5)
local o = 0
for zi = 0, H - 1 do
	local z = Z0 + (zi + 0.5) * STEP
	for xi = 0, W - 1 do
		local x = X0 + (xi + 0.5) * STEP
		local hit = workspace:Raycast(Vector3.new(x, 1400, z), Vector3.new(0, -1200, 0), params)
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
	if zi % 6 == 0 then task.wait() end
end
writefile("cowhub/dumps/wiki_map.bin", buffer.tostring(buf))

-- landmarks: pivots of named models in the scanned area
local marks = {}
local WANT = { "Barn", "FishermansHouse", "SlyMoon", "Orchard", "Windmill", "Well", "Catapult", "Campfire", "Farmhouse", "Creamery", "Hayloft" }
for _, d in workspace:GetDescendants() do
	if d:IsA("Model") then
		for _, w in WANT do
			if string.find(d.Name, w, 1, true) then
				local ok, piv = pcall(function() return d:GetPivot().Position end)
				if ok and piv.X > X0 and piv.X < X1 and piv.Z > Z0 and piv.Z < Z1 then
					table.insert(marks, { d.Name, math.round(piv.X), math.round(piv.Z), d:GetFullName() })
				end
				break
			end
		end
	end
end
writefile("cowhub/dumps/wiki_map.json", HttpService:JSONEncode({ X0 = X0, X1 = X1, Z0 = Z0, Z1 = Z1, Step = STEP, W = W, H = H, Marks = marks }))
print("[WikiMap] " .. W .. "x" .. H .. " marks=" .. #marks)
