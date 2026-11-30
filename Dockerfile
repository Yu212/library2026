FROM paperist/texlive-ja:2023-debian@sha256:13e8775e9d75893437d530df208274b6001484916d0e5e130ec7a9743bd63bb5
RUN apt-get update && apt-get install -y --no-install-recommends python3-pygments make poppler-utils && rm -rf /var/lib/apt/lists/*
ARG TL_REPO=https://ftp.tu-chemnitz.de/pub/tug/historic/systems/texlive/2023/tlnet-final
RUN tlmgr --repository "$TL_REPO" update --self && tlmgr --repository "$TL_REPO" install sourcecodepro ly1 minted fancyhdr titlesec tocloft pgf
WORKDIR /book
