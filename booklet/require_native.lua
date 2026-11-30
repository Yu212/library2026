-- A leftover TeX node would otherwise disappear when writing Typst.
function RawInline(node)
  if node.format == "latex" or node.format == "tex" then
    error("Typstへの手動移行が必要です: " .. node.text)
  end
end
RawBlock = RawInline
