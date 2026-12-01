-- Read-only icon export for the wiki. Draws each cosmetic's closet icon with the game's own
-- IconRegistry (same name lookup as CosmeticIndexCard.iconFor) inside a hidden ScreenGui and records
-- every block. Generic cards get colour #FF00FF so the wiki can swap in the coat's own colour.
-- Output: cowhub/dumps/wiki_icons.json
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local RS = game:GetService("ReplicatedStorage").CowGame
local CosmeticConfig = require(RS.Shared.CosmeticConfig)
local Design = RS.UI.Design
local IconRegistry = require(Design.IconRegistry)
local CosmeticIcons = require(Design.CosmeticIcons)
local MiningHatIcons = require(Design.MiningHatIcons)
local CaravanIcons = require(Design.CaravanIcons)
local ExpressionIcons = require(Design.ExpressionIcons)

local SLOT_CARD = { Coat = "CoatCard", Horns = "HornsCard", Bell = "BellCard", Headwear = "HatCard", Trail = "TrailCard",
	Hooves = "HoovesCard", Title = "Title", CoatDetail = "SpotsCoatCard", Emote = "Emote", Expression = "Emote" }
local OVERRIDE = { ClassicCoat = "PlainCoatCard", BrownCoat = "PlainCoatCard", BlackCoat = "PlainCoatCard", TinyBarn = "BarnHatCard",
	OGStrawberryCoat = "StrawberryCoatCard", OGBlueberryCoat = "BlueberryCoatCard", Emote_Inspect = "MooCurious",
	Emote_HoofShuffle = "EmoteHoofShuffle", Emote_Windblown = "EmoteWindblown", Emote_NiceMoo = "EmoteEarned" }
local function iconFor(id, slot)
	if OVERRIDE[id] then return OVERRIDE[id] end
	local card = id .. "Card"
	if CosmeticIcons[card] or MiningHatIcons[card] or CaravanIcons.Has(card) then return card end
	if ExpressionIcons[id] then return id end
	return SLOT_CARD[slot] or "Wardrobe"
end

local function hex(c)
	return string.format("%02x%02x%02x", math.round(c.R * 255), math.round(c.G * 255), math.round(c.B * 255))
end
local function r2(n) return math.round(n * 100) / 100 end

local SIZE = 96
local gui = Instance.new("ScreenGui")
gui.Name = "WikiIconProbe"
gui.IgnoreGuiInset = true
gui.DisplayOrder = -1000
local holder = Instance.new("Frame")
holder.BackgroundTransparency = 1
holder.Position = UDim2.fromOffset(-4000, -4000)
holder.Size = UDim2.fromOffset(SIZE, SIZE)
holder.Parent = gui
gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")

local SENTINEL = Color3.fromRGB(255, 0, 255)
local out = { Size = SIZE, Icons = {}, Names = {}, Errors = {} }
local cache = {}
local n = 0
for id, def in CosmeticConfig.Definitions do
	if def.HiddenFromIndex or def.Disabled then continue end
	local name = iconFor(id, def.Slot or "Coat")
	out.Names[id] = name
	if cache[name] then continue end
	local ok, err = pcall(function()
		local icon = IconRegistry.create(name, SIZE, SENTINEL)
		icon.Position = UDim2.fromOffset(0, 0)
		icon.Parent = holder
		task.wait()
		local origin = icon.AbsolutePosition
		local blocks = {}
		local order = 0
		local function walk(inst)
			for _, d in inst:GetChildren() do
				order += 1
				if d:IsA("GuiObject") and d.Visible then
					local rec = { r2(d.AbsolutePosition.X - origin.X), r2(d.AbsolutePosition.Y - origin.Y), r2(d.AbsoluteSize.X), r2(d.AbsoluteSize.Y),
						hex(d.BackgroundColor3), r2(d.BackgroundTransparency), r2(d.Rotation), d.ZIndex, order }
					local corner = d:FindFirstChildOfClass("UICorner")
					rec[10] = corner and r2(corner.CornerRadius.Scale * math.min(d.AbsoluteSize.X, d.AbsoluteSize.Y) + corner.CornerRadius.Offset) or 0
					local grad = d:FindFirstChildOfClass("UIGradient")
					if grad then
						local ks = {}
						for _, k in grad.Color.Keypoints do table.insert(ks, { r2(k.Time), hex(k.Value) }) end
						rec[11] = { r2(grad.Rotation), ks }
					end
					local stroke = d:FindFirstChildOfClass("UIStroke")
					if stroke and stroke.Enabled then rec[12] = { hex(stroke.Color), r2(stroke.Thickness), r2(stroke.Transparency) } end
					if d:IsA("ImageLabel") and d.ImageTransparency < 1 and d.Image ~= "" then rec[13] = { d.Image, hex(d.ImageColor3), r2(d.ImageTransparency) } end
					if d:IsA("TextLabel") and d.TextTransparency < 1 and d.Text ~= "" then rec[14] = { d.Text, hex(d.TextColor3), r2(d.TextSize) } end
					table.insert(blocks, rec)
				end
				walk(d)
			end
		end
		walk(icon)
		cache[name] = true
		out.Icons[name] = blocks
		icon:Destroy()
	end)
	if not ok then out.Errors[name] = tostring(err) end
	n += 1
end
gui:Destroy()
writefile("cowhub/dumps/wiki_icons.json", HttpService:JSONEncode(out))
print("[WikiIcons] icons=" .. n)
