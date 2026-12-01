-- Read-only union scan for the wiki. Union parts expose no mesh data to clients, so this samples
-- each coat union's collision shape with raycasts inside a hidden WorldModel and records surface
-- points in the union's local space. Output: cowhub/dumps/wiki_unions.json
local HttpService = game:GetService("HttpService")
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

local function r3(n) return math.round(n * 1000) / 1000 end
local out = { Unions = {} }
local N = 40 -- rays per axis side
local function scan(u)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { u }
	local prevQuery = u.CanQuery
	u.CanQuery = true
	local cf, s = u.CFrame, u.Size
	local pts = {}
	for axis = 1, 3 do
		local a = axis % 3 + 1
		local b = (axis + 1) % 3 + 1
		for i = 0, N do
			for j = 0, N do
				for _, sign in { -1, 1 } do
					local p = { 0, 0, 0 }
					p[a] = (i / N - 0.5) * s[({ "X", "Y", "Z" })[a]] * 0.999
					p[b] = (j / N - 0.5) * s[({ "X", "Y", "Z" })[b]] * 0.999
					p[axis] = sign * (s[({ "X", "Y", "Z" })[axis]] / 2 + 1)
					local dir = { 0, 0, 0 }
					dir[axis] = -sign * (s[({ "X", "Y", "Z" })[axis]] + 2)
					local origin = cf:PointToWorldSpace(Vector3.new(p[1], p[2], p[3]))
					local d = cf:VectorToWorldSpace(Vector3.new(dir[1], dir[2], dir[3]))
					local hit = world:Raycast(origin, d, params)
					if hit then
						local l = cf:PointToObjectSpace(hit.Position)
						table.insert(pts, { r3(l.X), r3(l.Y), r3(l.Z) })
					end
				end
			end
		end
		task.wait()
	end
	u.CanQuery = prevQuery
	return pts
end

local W = CosmeticConfig.Wardrobe
for _, coatId in { "HatsuneMiCow", "WindmillAtDusk" } do
	local eq = table.clone(CosmeticConfig.Defaults or {})
	eq.Coat = coatId
	pcall(function() W.Select(eq, W.Classify(coatId), coatId) end)
	CosmeticAppearance.Apply(cow, root, eq, nil)
	task.wait()
	for _, d in cow:GetDescendants() do
		if d:IsA("UnionOperation") and d.Transparency < 0.98 then
			table.insert(out.Unions, { coat = coatId, name = d.Name, size = { r3(d.Size.X), r3(d.Size.Y), r3(d.Size.Z) },
				fidelity = d.CollisionFidelity.Name, points = scan(d) })
		end
	end
end
cow:Destroy()
gui:Destroy()
writefile("cowhub/dumps/wiki_unions.json", HttpService:JSONEncode(out))
print("[WikiUnions] " .. #out.Unions)
