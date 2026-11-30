# ICPC Team Reference

A4縦・2段組の競技プログラミング用冊子です。本文と組版ツールを同じリポジトリで管理します。

## PDFを作る

Docker と Make を用意し、リポジトリ直下で実行します。

```sh
make image
make pdf
```

PDF は `build/library.pdf` に生成されます。通常ビルドは目次のページ番号が安定するまで組版します。`make test_pdf` は前回の目次を使う簡易ビルドです。初回は通常ビルドと同じ動作になります。`make test_pdf TOC=path/to/sample.toc` で手元の目次も指定できます。`make stat` は原稿ごとの分量、`make tex` は組版用ソースを出力します。main の更新時に GitHub Releases からPDFをダウンロードできます。

## 原稿を編集する

`src/<章>/<ファイル>` を直接編集してください。章と項目はファイル名順です。末尾が `ignore` の章と原稿は掲載対象から外れます。見出しは `titles.json` またはファイル内の `==HEADER==` と `==CONTENT==` の間の `title:` で指定できます。`titles.json` の見出しはプレーンテキストです。対応するコード本文でも `@` はそのまま印刷されます。

C++・Python・シェル・Rust のコード、日本語のメモ、TeX の表・数式を収録できます。`BEGIN IGNORE` から `END IGNORE` の間は印刷から除かれます。`nowrap: yes` は短い行の連結を無効にします。TeX 原稿とコード内の明示的な `@...@` を組版できるため、ビルドには upLaTeX と dvipdfmx を使います。`config.json` でヘッダーと余白を指定します。

コードの各行の左にある2文字は、その行の照合用ハッシュです。`python3 booklet/hash_lines.py < file.cpp` で、入力した行に同じ方式の値を付けられます。テンプレート集の `hash.sh` は入力全体を対象にした6文字のハッシュです。

## ライセンス

このリポジトリの組版ツールと自作部分は CC0 です。第三者による原稿については各原稿に適用される条件に従ってください。

`make pdf CONFIG_FILE=config_wide.json` で広い余白を使えます。Dockerを使わずにビルドする場合は、同じTeX環境とPygmentsを用意して `python3 booklet/build.py` を実行してください。
