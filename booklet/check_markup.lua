-- Keep unsupported raw markup from disappearing when Pandoc writes the manuscript.
function RawInline(node)
  if node.format ~= FORMAT and node.format ~= "html" then
    error("Typstに変換できない記法です (" .. node.format .. "): " .. node.text)
  end
end

RawBlock = RawInline
