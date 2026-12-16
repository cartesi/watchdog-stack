-- crisium_outputs: an --output-handler module for crisium. crisium calls the function this module returns
-- with each output of each accepted input, inside a pass, so it only appends one JSON line per output to
-- CRISIUM_OUTPUTS_LOG and returns. Whoever applies rules to the outputs reads that file.
local path = os.getenv("CRISIUM_OUTPUTS_LOG") or "crisium-outputs.jsonl"
local FIELDS = { "label", "epoch_number", "input_index", "input_output_offset", "output_index", "output_data" }

return function(output)
    local parts = { string.format('"time":"%s"', os.date("!%Y-%m-%dT%H:%M:%SZ")) }
    for _, name in ipairs(FIELDS) do
        local value = output[name]
        if type(value) == "number" then
            parts[#parts + 1] = string.format('"%s":%d', name, value)
        elseif value ~= nil then
            parts[#parts + 1] = string.format('"%s":"%s"', name, tostring(value):gsub('[\\"%c]', ""))
        end
    end
    local f = assert(io.open(path, "a"))
    f:write("{", table.concat(parts, ","), "}\n")
    f:close()
end
