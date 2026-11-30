FROM ghcr.io/typst/typst:0.15.1 AS compiler
FROM pandoc/core:3.14
COPY --from=compiler /bin/typst /usr/local/bin/typst
USER root
RUN apk add --no-cache python3 py3-pygments curl ca-certificates
ARG SOURCE_CODE_PRO=803b7e23ec97ae58b6232ea76519a76d428ba268
ARG HARANO_AJI=f0f692c1e39593751a4796082fa5232185d91ecd
RUN set -eu; cd /usr/local/share; mkdir -p fonts/booklet licenses/booklet; \
    base="https://raw.githubusercontent.com/adobe-fonts/source-code-pro/${SOURCE_CODE_PRO}"; \
    for weight in Regular Bold; do \
      file="SourceCodePro-${weight}.otf"; curl -fsSL --retry 3 "$base/OTF/$file" -o "fonts/booklet/$file"; \
    done; curl -fsSL --retry 3 "$base/LICENSE.md" -o licenses/booklet/SourceCodePro; \
    base="https://raw.githubusercontent.com/trueroad/HaranoAjiFonts/${HARANO_AJI}"; \
    for file in HaranoAjiGothic-Medium.otf HaranoAjiMincho-Regular.otf; do \
      curl -fsSL --retry 3 "$base/$file" -o "fonts/booklet/$file"; \
    done; curl -fsSL --retry 3 "$base/LICENSE" -o licenses/booklet/HaranoAji
ENV TYPST_FONT_PATHS=/usr/local/share/fonts/booklet
WORKDIR /book
ENTRYPOINT []
