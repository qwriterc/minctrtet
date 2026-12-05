-- factory mod: playback stage
-- يشغّل الحركة المسجّلة: يضع كل كيان في موضعه كل عينة زمنية.
-- ملف التسجيل يُقرأ من إعداد العالم factory_playback.input

local data = nil
local cursor = 0
local interval = nil

local function load_recording(path)
	local file = io.open(path, "r")
	if not file then
		return nil
	end
	local text = file:read("*a")
	file:close()
	return minetest.parse_json(text)
end

local function apply_frame(frame)
	for name, state in pairs(frame.entities or {}) do
		local ref = minetest.get_player_by_name(name)
		if ref then
			ref:set_pos(vector.new(state.pos.x, state.pos.y, state.pos.z))
			ref:set_yaw(state.yaw or 0)
		end
		local mob = minetest.luaentities and minetest.luaentities["mob_" .. name]
		if mob and mob.object then
			mob.object:set_pos(vector.new(state.pos.x, state.pos.y, state.pos.z))
			mob.object:set_yaw(state.yaw or 0)
		end
	end
end

local function on_step(dtime)
	if not data then
		return
	end
	cursor = cursor + dtime
	local index = math.floor(cursor * (data.hz or 20)) + 1
	local frame = data.frames and data.frames[index]
	if frame then
		apply_frame(frame)
	end
end

minetest.register_on_mods_loaded(function()
	local path = minetest.settings:get("factory_playback.input")
	if path then
		data = load_recording(path)
		interval = data and (1 / (data.hz or 20)) or nil
		minetest.log("action", "[factory_playback] loaded " .. tostring(data and #(data.frames or {}) or 0) .. " frames")
	end
	minetest.register_globalstep(on_step)
end)
