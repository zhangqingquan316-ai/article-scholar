-- Pandoc Lua filter: default image width when report.md omits {width=...}
-- Figure placement [H] is applied in md2tex post-process (writer emits plain figure).

local DEFAULT_WIDTH = "72%"

function Image(el)
  if not el.attr then
    el.attr = pandoc.Attr("", {}, {})
  end
  local attrs = el.attr.attributes or {}
  if attrs.width == nil and attrs.height == nil then
    attrs.width = DEFAULT_WIDTH
    el.attr.attributes = attrs
  end
  return el
end
