-- Read-only union scan v2 for the wiki (local copies only). Rebuilds each coat union with precise
-- collision via GeometryService, then casts rays along X across a fine Y/Z grid and records every
-- surface crossing so concave shapes survive. Output: cowhub/dumps/wiki_unions2.json
local HttpService = game:GetService("HttpService")
local GeometryService = game:GetService("GeometryService")
local Players = game:GetService("Players")
local Shared = game:GetService("ReplicatedStorage").CowGame.Shared
local CosmeticConfig = require(Shared.CosmeticConfig)
local CosmeticAppearance = require(Shared.CosmeticAppearance)

local char = Players.LocalPlayer.Character
local was = char.Archivable
char.Archivable = true
local cow = char:Clone()
char.Archivable = was
for _, d in cow:GetDescendants() do
	if d:IsA("LuaSourceContainer") or d:IsA("Sound") or d:IsA("BillboardGui") or d:IsA("SurfaceGui") or d:IsA("ProximityPrompt") then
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
gui.Enabled = false
local vpf = Instance.new("ViewportFrame", gui)
local world = Instance.new("WorldModel", vpf)
gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
local root = cow:FindFirstChild("HumanoidRootPart")
cow.PrimaryPart = root
cow.Parent = world
cow:PivotTo(CFrame.identity)
CosmeticAppearance.CaptureBase(cow)

local STEP = 0.07
local function r3(n) return math.round(n * 1000) / 1000 end
local function scan(src)
	local a = src:Clone()
	local b = src:Clone()
	for _, c in a:GetChildren() do c:Destroy() end
	for _, c in b:GetChildren() do c:Destroy() end
	a.CFrame, b.CFrame = CFrame.identity, CFrame.identity
	a.Parent, b.Parent = world, world
	local res = GeometryService:UnionAsync(a, { b }, { CollisionFidelity = Enum.CollisionFidelity.PreciseConvexDecomposition, SplitApart = false })
	a:Destroy(); b:Destroy()
	local u = res[1]
	u.CFrame = CFrame.identity
	u.CanQuery = true
	u.Parent = world
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { u }
	local s = u.Size
	local ny, nz = math.max(2, math.ceil(s.Y / STEP)), math.max(2, math.ceil(s.Z / STEP))
	local L = s.X / 2 + 0.5
	local rays = {}
	for j = 0, ny - 1 do
		local y = (j + 0.5) / ny * s.Y - s.Y / 2
		for k = 0, nz - 1 do
			local z = (k + 0.5) / nz * s.Z - s.Z / 2
			local xs = {}
			local x = -L
			for _ = 1, 24 do
				local hit = world:Raycast(Vector3.new(x, y, z), Vector3.new(L - x, 0, 0), params)
				if not hit then break end
				table.insert(xs, r3(hit.Position.X))
				x = hit.Position.X + 0.002
			end
			-- exits are found casting back from the far side
			local back = {}
			x = L
			for _ = 1, 24 do
				local hit = world:Raycast(Vector3.new(x, y, z), Vector3.new(-L - x, 0, 0), params)
				if not hit then break end
				table.insert(back, r3(hit.Position.X))
				x = hit.Position.X - 0.002
			end
			rays[j * nz + k + 1] = { xs, back }
		end
		if j % 4 == 0 then task.wait() end
	end
	u:Destroy()
	return { size = { r3(s.X), r3(s.Y), r3(s.Z) }, ny = ny, nz = nz, rays = rays }
end

local out = { Unions = {}, Errors = {} }
local W = CosmeticConfig.Wardrobe
for _, coatId in { "HatsuneMiCow", "WindmillAtDusk" } do
	local eq = table.clone(CosmeticConfig.Defaults or {})
	eq.Coat = coatId
	pcall(function() W.Select(eq, W.Classify(coatId), coatId) end)
	CosmeticAppearance.Apply(cow, root, eq, nil)
	task.wait()
	for _, d in cow:GetDescendants() do
		if d:IsA("UnionOperation") and d.Transparency < 0.98 then
			local ok, r = pcall(scan, d)
			if ok then
				r.name = d.Name
				r.coat = coatId
				table.insert(out.Unions, r)
			else
				out.Errors[d.Name] = tostring(r)
			end
		end
	end
end
cow:Destroy()
gui:Destroy()
writefile("cowhub/dumps/wiki_unions2.json", HttpService:JSONEncode(out))
print("[WikiUnions2] " .. #out.Unions)
