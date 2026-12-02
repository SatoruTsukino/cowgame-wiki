-- Read-only: download the CURRENT in-game Atlas (Barn Book map) for the wiki.
-- Saves the Surface layer's revision/levels/anchors/zone polygons, every L1 tile (whole map, 4 studs/px)
-- and the L0 tiles (2 studs/px) covering the pastures and Cow Town, as raw RGBA.
-- Output: cowhub/dumps/atlas_live/meta.json, cowhub/dumps/atlas_live/<assetnum>.rgba
local HttpService = game:GetService("HttpService")
local AssetService = game:GetService("AssetService")
local Shared = game:GetService("ReplicatedStorage").CowGame.Shared
local Tiles = require(Shared.AtlasTileAssets)
local Manifest = require(Shared.AtlasManifest)
local FieldCatalog = require(Shared.FieldCatalog)
local BoundaryGeometry = require(Shared.BoundaryGeometry)
local DIR = "cowhub/dumps/atlas_live"
if not isfolder(DIR) then makefolder(DIR) end
local S = Tiles.Layers.Surface
local meta = { Revision = S.Revision, Bounds = S.Bounds, Levels = {}, Anchors = {}, Zones = {}, Errors = {} }
local want = {}
for _, lv in S.Levels do
	local rec = { Id = lv.Id, StudsPerPixel = lv.StudsPerPixel, Tiles = {} }
	for _, t in lv.Tiles do
		table.insert(rec.Tiles, { t.X, t.Z, t.MinX, t.MaxX, t.MinZ, t.MaxZ, t.Image })
		local pasture = t.MaxX > -2400 and t.MinX < 800 and t.MaxZ > -200 and t.MinZ < 1300
		if lv.Id == "L1" or (lv.Id == "L0" and pasture) then table.insert(want, t.Image) end
	end
	table.insert(meta.Levels, rec)
end
for _, a in Manifest.InitialAnchors or {} do table.insert(meta.Anchors, { a.Id, a.Category, a.Label, a.X, a.Z, a.LayerId }) end
pcall(function()
	for _, z in FieldCatalog.GetBoundaries().Zones do
		local shapes = {}
		for _, sh in z.Shapes do
			local poly = {}
			for _, p in BoundaryGeometry.Polygon(sh) do table.insert(poly, { math.round(p[1] * 10) / 10, math.round(p[2] * 10) / 10 }) end
			table.insert(shapes, { Op = sh.Operation, Poly = poly })
		end
		table.insert(meta.Zones, { Id = z.Id, Name = (FieldCatalog.Get(z.Id) or {}).DisplayName, Shapes = shapes })
	end
end)
local done = 0
for _, id in want do
	local ok, err = pcall(function()
		local img = AssetService:CreateEditableImageAsync(Content.fromUri(id))
		writefile(DIR .. "/" .. string.match(id, "%d+") .. ".rgba", buffer.tostring(img:ReadPixelsBuffer(Vector2.zero, img.Size)))
		meta[string.match(id, "%d+")] = { img.Size.X, img.Size.Y }
		img:Destroy()
	end)
	if ok then done += 1 else meta.Errors[id] = tostring(err) end
	task.wait()
end
meta.Downloaded = done
writefile(DIR .. "/meta.json", HttpService:JSONEncode(meta))
print("[WikiAtlasLive] revision=" .. tostring(S.Revision) .. " tiles=" .. done .. "/" .. #want)
