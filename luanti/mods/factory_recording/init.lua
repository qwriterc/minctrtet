-- factory mod: recording stage
-- يسجّل موقع ودوران كل كيان وكل حدث بتردد ثابت في ملف JSON.
-- يشغّل المحرّك سطرًا: luanti --gameid voxelibre --worldname stage --mods ../mods

local RECORD_HZ = 20            -- تردد ثابت: 20 عينة في الثانية
local INTERVAL = 1 / RECORD_HZ
local MAX_FRAMES = 60 * 60 * RECORD_HZ   -- ساعة كحد أقصى
local tracked = {}              -- كل كيان نتبعه: uuid -> {id, name}
local frames = {}               -- كل عينة زمنية: جدول حالات
local events = {}               -- أحداث: انفجار وغيره
local accumulator = 0
local frame_index = 0

local function snapshot(pos)
	return {x = math.floor(pos.x * 1000) / 1000,
	        y = math.floor(pos.y * 1000) / 1000,
	        z = math.floor(pos.z * 1000) / 1000}
end

local function rotation_snapshot(ref)
	-- دوران Luanti حول المحور y بالراديان؛ نقيّسه مرة واحدة ونخزّنه كما هو
	local r = ref:get_yaw() or 0
	return math.floor(r * 1000) / 1000
end

local function serialize()
	local out = {hz = RECORD_HZ, frames = frames, events = events}
	return minetest.write_json(out, true)
end

local function flush(path)
	local file = io.open(path, "w")
	if file then
		file:write(serialize())
		file:close()
	end
end

minetest.register_on_newplayer(function(player)
	tracked[player:get_player_name()] = true
end)

minetest.register_on_joinplayer(function(player)
	tracked[player:get_player_name()] = true
end)

-- أحداث: انفجار TNT (قوة محدودة 2.5 كي يبقى المسرح واقفًا ما لم تثبت التجربة غير ذلك)
local function on_tnt_explode(pos, strength)
	events[#events + 1] = {t = frame_index / RECORD_HZ, kind = "explosion",
	                       pos = snapshot(pos), strength = strength}
end

-- ربط انفجارات TNT: نستمع عبر on_mods_loaded عند توفر الواجهة المعيارية
minetest.register_on_mods_loaded(function()
	local tnt_mod = rawget(_G, "tnt")
	if tnt_mod and type(tnt_mod.explode) == "function" then
		local original = tnt_mod.explode
		tnt_mod.explode = function(pos, strength, ...)
			on_tnt_explode(pos, math.min(strength or 0, 2.5))
			return original(pos, strength, ...)
		end
	end
end)

minetest.register_globalstep(function(dtime)
	accumulator = accumulator + dtime
	if accumulator < INTERVAL then
		return
	end
	accumulator = accumulator - INTERVAL
	frame_index = frame_index + 1
	if frame_index > MAX_FRAMES then
		return
	end

	local sample = {t = math.floor(frame_index * INTERVAL * 1000) / 1000, entities = {}}
	for name in pairs(tracked) do
		local ref = minetest.get_player_by_name(name)
		if ref then
			sample.entities[name] = {
				pos = snapshot(ref:get_pos()),
				yaw = rotation_snapshot(ref),
			}
		end
	end
	for _, ref in pairs(minetest.luaentities or {}) do
		local obj = ref.object
		if obj then
			local pos = obj:get_pos()
			if pos then
				sample.entities["mob_" .. (ref.name or tostring(_))] = {
					pos = snapshot(pos),
					yaw = rotation_snapshot(obj),
				}
			end
		end
	end
	frames[#frames + 1] = sample
end)

-- مسار الملف يُعطى عبر إعداد العالم: factory_recording.output
minetest.register_on_shutdown(function()
	local path = minetest.settings:get("factory_recording.output") or "recording.json"
	flush(path)
	minetest.log("action", "[factory_recording] flushed " .. tostring(#frames) .. " frames to " .. path)
end)
