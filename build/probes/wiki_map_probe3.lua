-- Read-only world map scan for the wiki (v3, 1 stud per cell: all pasture zones, out to the Cow Town bridge).
-- Rays straight down record colour + height (in quarter studs) per cell.
-- Output: cowhub/dumps/wiki_map3.bin and wiki_map3.json
local HttpService = game:GetService("HttpService")
local terrain = workspace.Terrain
local X0, X1, Z0, Z1, STEP = -960, 720, -80, 1160, 1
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
		buffer.writei16(buf, o + 3, math.clamp(math.round(y * 4), -32000, 32000))
		o += 5
	end
	if zi % 2 == 0 then task.wait() end
end
writefile("cowhub/dumps/wiki_map3.bin", buffer.tostring(buf))

local areas, marks = {}, {}
writefile("cowhub/dumps/wiki_map3.json", HttpService:JSONEncode({ X0 = X0, X1 = X1, Z0 = Z0, Z1 = Z1, Step = STEP, W = W, H = H, Areas = areas, Marks = marks }))
print("[WikiMap3] " .. W .. "x" .. H .. " areas=" .. #areas .. " marks=" .. #marks)
