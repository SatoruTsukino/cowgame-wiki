-- Read-only asset export for the wiki: reads vertices/UVs of the cow meshes and downsampled
-- pixels of the coat textures listed in cowhub/dumps/wiki_assets_todo.json.
-- Output: cowhub/dumps/wikimesh/<n>.json and cowhub/dumps/wikitex256/<assetnum>.rgba (256x256 RGBA)
local AssetService = game:GetService("AssetService")
local HttpService = game:GetService("HttpService")
local todo = HttpService:JSONDecode(readfile("cowhub/dumps/wiki_assets_todo.json"))
for _, d in { "cowhub/dumps/wikimesh", "cowhub/dumps/wikitex256" } do
	if not isfolder(d) then makefolder(d) end
end
local function r4(n) return math.round(n * 10000) / 10000 end
local errors, done = {}, { meshes = 0, textures = 0 }

for i, id in todo.meshes do
	local ok, err = pcall(function()
		local em = AssetService:CreateEditableMeshAsync(Content.fromUri(id))
		local vIndex, uvIndex, pos, uvs, tri = {}, {}, {}, {}, {}
		local nv, nu = 0, 0
		for _, f in em:GetFaces() do
			local fv = em:GetFaceVertices(f)
			local fu = em:GetFaceUVs(f)
			for k = 1, 3 do
				local v = fv[k]
				if not vIndex[v] then
					local p = em:GetPosition(v)
					vIndex[v] = nv
					nv += 1
					table.insert(pos, r4(p.X)); table.insert(pos, r4(p.Y)); table.insert(pos, r4(p.Z))
				end
				local u = fu and fu[k]
				local ui = -1
				if u then
					if not uvIndex[u] then
						local t = em:GetUV(u)
						uvIndex[u] = nu
						nu += 1
						table.insert(uvs, r4(t.X)); table.insert(uvs, r4(t.Y))
					end
					ui = uvIndex[u]
				end
				table.insert(tri, vIndex[v]); table.insert(tri, ui)
			end
		end
		em:Destroy()
		writefile("cowhub/dumps/wikimesh/m" .. (string.match(id, "%d+") or tostring(i)) .. ".json", HttpService:JSONEncode({ id = id, v = pos, u = uvs, f = tri }))
	end)
	if ok then done.meshes += 1 else errors[id] = tostring(err) end
	if i % 4 == 0 then task.wait() end
end

local S = 256
for i, id in todo.textures do
	local ok, err = pcall(function()
		local ei = AssetService:CreateEditableImageAsync(Content.fromUri(id))
		local w, h = ei.Size.X, ei.Size.Y
		local src = ei:ReadPixelsBuffer(Vector2.zero, ei.Size)
		ei:Destroy()
		local out = buffer.create(S * S * 4)
		for y = 0, S - 1 do
			local sy = math.floor((y + 0.5) * h / S)
			for x = 0, S - 1 do
				local sx = math.floor((x + 0.5) * w / S)
				local o = (sy * w + sx) * 4
				buffer.writeu32(out, (y * S + x) * 4, buffer.readu32(src, o))
			end
		end
		local num = string.match(id, "%d+") or tostring(i)
		writefile("cowhub/dumps/wikitex256/" .. num .. ".rgba", buffer.tostring(out))
	end)
	if ok then done.textures += 1 else errors[id] = tostring(err) end
	if i % 4 == 0 then task.wait() end
end
writefile("cowhub/dumps/wiki_assets256_done.json", HttpService:JSONEncode({ done = done, errors = errors }))
print("[WikiAssets] meshes=" .. done.meshes .. " textures=" .. done.textures)
