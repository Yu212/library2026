# ICPC Team Reference

競技プログラミング用の冊子をTypstでA4縦・2段に組みます。

## PDFを作る

DockerとMakeを用意し、リポジトリ直下で実行します。

```sh
make image
make pdf
```

PDFは `build/library.pdf`、その組版ソースは `build/library.typ` に出力されます。目次のページ番号は本文から自動生成します。main を更新すると、GitHub Releases に `library.pdf` が掲載されます。

- `make typ` で組版ソースだけを書き出せます。
- `make migrate-typst INPUT=原稿.md OUTPUT=原稿.typ` でMarkdownの原稿をTypstに変換できます。
- `make stat` で本文の行数と原稿ごとの分量を確認できます。
- `make pdf CONFIG_FILE=config_wide.json` で広い余白を使えます。通常の余白とヘッダーは `config.json` で指定します。

Dockerを使わずにビルドする場合は、Typst 0.15.1、Python、Pygments、Pandoc 3.14、Source Code Pro、原ノ味フォントを用意し、`python3 booklet/build.py` を実行してください。

## 原稿を編集する

原稿は `src/<章>/<ファイル>` に置きます。章と原稿はファイル名順に並び、名前の末尾が `ignore` のものは掲載対象から外れます。C/C++、Python、シェル、Rust のコード、TypstやMarkdownの表・数式・メモを収録できます。

見出しは `titles.json` または原稿内の `==HEADER==` と `==CONTENT==` の間の `title:` で指定します。`titles.json` の見出しはプレーンテキストで、対応するコード中の `@` もそのまま印刷されます。コード内に数式を組む場合は原稿側で見出しを指定し、Typstの式を `@...@` で囲みます。

`BEGIN IGNORE` から `END IGNORE` の間は印刷から除かれます。C/C++ の `#pragma`、`#include`、`#define` などは、継続行も含めて原稿の改行を保ちます。ヘッダーに `nowrap: yes` を指定すると、ほかの短いコード行の連結も止められます。`toc: stop` を指定すると、その項目以降は本文のみに掲載されます。

コードの各行の左にある2文字は照合用ハッシュです。`python3 booklet/hash_lines.py < file.cpp` で、入力した行に同じ方式の値を付けられます。テンプレート集の `hash.sh` は入力全体を対象にした6文字のハッシュです。

## ライセンス

このリポジトリの組版ツールと自作部分は CC0 です。第三者による原稿については各原稿に適用される条件に従ってください。
