"""Render the typesetting source for a two-column Japanese code booklet."""

import re


PREAMBLE = r"""
\documentclass[uplatex,dvipdfmx,a4paper,10pt,english,twocolumn]{jsarticle}
\usepackage[T1]{fontenc}
\usepackage{sourcecodepro}
\renewcommand{\familydefault}{\ttdefault}
\usepackage{amsmath,tikz}
\usepackage{geometry}
\usepackage{fancyhdr}
\usepackage{titlesec,tocloft}
\usepackage{xcolor}
\usepackage{minted}
\geometry{left=__LEFT__,right=__RIGHT__,top=__TOP__,bottom=__BOTTOM__}
\setlength{\headsep}{-5pt}
\setlength{\footskip}{3.6pt}
\setlength{\columnsep}{1pt}
\pagestyle{fancy}
\fancyhf{}
\newcommand{\BookletHeaderFont}{\renewcommand{\baselinestretch}{1}\normalfont\mdseries\fontsize{9.7pt}{12pt}\selectfont}
\fancyhead[L]{\BookletHeaderFont __HEADER__}
\fancyhead[R]{\renewcommand{\baselinestretch}{1}\normalfont\normalsize\thepage}
\renewcommand{\headrulewidth}{0.4pt}
\renewcommand{\footrulewidth}{0pt}


\titleformat{\section}{\normalfont\large\bfseries}{\thesection}{1em}{}
\titleformat{\subsection}{\normalfont\normalsize\bfseries}{\thesubsection}{1em}{}
\titlespacing*{\section}{0pt}{-3pt}{-1pt}
\titlespacing*{\subsection}{0pt}{-9pt}{-7pt}

\setlength{\cftbeforesecskip}{5pt}
\setlength{\cftbeforesubsecskip}{0pt}
\renewcommand{\cftsecdotsep}{\cftdotsep}
\cftsetindents{subsection}{0pt}{10pt}
\renewcommand{\cftsubsecleader}{}
\newcommand{\BookletTocItem}[2]{\mbox{#1(#2)}}
\newcommand{\BookletTocSep}{\space/\space}
\newcommand{\BookletTocStop}{}
\DeclareRobustCommand{\notoc}{\addtocontents{toc}{\protect\BookletTocStop}}
\makeatletter
\newcommand{\BookletContents}{%
  \begingroup
  \renewcommand{\baselinestretch}{1}\footnotesize\mdseries
  \fontsize{\f@size}{9.5pt}\selectfont
  \@starttoc{toc}\par\endgroup
  \addvspace{1em}}

% The marks are inserted into the following page. Keeping the overlay in
% the vertical list also preserves the first-column baseline after a page break.
\newcommand{\BookletMarks}{%
  \begin{tikzpicture}[remember picture,overlay]
    \edef\TickTotal{\the\numexpr\value{page}+1\relax}%
    \ifnum\TickTotal>9 \ifnum\TickTotal<17
      \foreach \index in {1,...,\TickTotal}{
        \pgfmathsetlengthmacro{\TickOffset}{(\paperwidth+10mm)*\index/(\TickTotal+1)-5mm}
        \draw[line width=.5mm] ([xshift=\TickOffset,yshift=-292mm]current page.south west)
          -- ++(0,3mm);
      }
    \fi\fi
  \end{tikzpicture}}
\AddToHook{shipout/after}{\BookletMarks}
\makeatother

\definecolor{BookletRule}{gray}{0.8}
\newcommand{\BookletCodeFont}{\fontsize{8pt}{9.5pt}\selectfont}
\newcommand{\BookletHash}[1]{{\ttfamily\bfseries\fontsize{6.1pt}{9pt}\selectfont #1\space}}
\usemintedstyle{vs}
\setminted{fontsize=\BookletCodeFont,fontseries=b,tabsize=2,obeytabs=true,
  breaklines=true,breakanywhere=true,frame=lines,rulecolor=\color{BookletRule},
  firstnumber=1,stripnl=false}

\begin{document}
\footnotesize\BookletContents
\normalsize\bfseries
\renewcommand{\baselinestretch}{0.9}
"""


LEXERS = {"cpp": "cpp", "py": "python", "rs": "rust", "sh": "python", "md": "text"}
TEX_CHARS = {
    "\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "#": r"\#",
    "$": r"\$", "%": r"\%", "&": r"\&", "_": r"\_", "^": r"\textasciicircum{}",
    "~": r"\textasciitilde{}",
}


def _literal_text(value):
    return "".join(TEX_CHARS.get(char, char) for char in value)


def _delimiter(lines):
    """Use a character absent from the input to preserve literal @ characters."""
    used = set("".join(lines))
    for char in "|!?+;:/=":
        if char not in used:
            return char
    return next(chr(code) for code in range(0xE000, 0xF900) if chr(code) not in used)


def _code(entry, serial):
    lines = entry["lines"]
    hashes = entry["hashes"]
    if len(hashes) != len(lines):
        raise ValueError(f'{entry["title"]}: each code line needs one hash field')
    lexer = LEXERS[entry["ext"]]
    mark = _delimiter(lines) if entry.get("literal") else "@"
    options = f"escapeinside={mark}{mark}"
    labels = [(_literal_text(value) if value.strip() else r"\phantom{00}") for value in hashes]
    out = [r"\begingroup"]
    # Pygments suppresses its TeX delimiter in multiline comments and strings.
    # For these entries fvextra supplies the same prefix to each original line.
    if lexer != "text" and any("/*" in line or '"' * 3 in line or "'" * 3 in line
                               or 'R"' in line or line.endswith("\\") for line in lines):
        for index, label in enumerate(labels, start=1):
            out.append(rf"\expandafter\def\csname BookletHash{index}\endcsname{{{label}}}")
        out.append(r"\renewcommand{\FancyVerbFormatText}[1]{"
                   r"\BookletHash{\csname BookletHash\arabic{FancyVerbLine}\endcsname}#1}")
    else:
        lines = [rf"{mark}\BookletHash{{{label}}}{mark}{line}"
                 for label, line in zip(labels, lines)]
    # A Markdown or code example may itself contain the minted terminator.
    env = "minted"
    if any(r"\end{minted}" in line for line in lines):
        env = f"BookletListing{serial}"
        while any(rf"\end{{{env}}}" in line for line in lines):
            env += "X"
        out.append(rf"\newminted[{env}]{{{lexer}}}{{{options}}}")
        out.append(rf"\begin{{{env}}}")
    else:
        out.append(rf"\begin{{minted}}[{options}]{{{lexer}}}")
    out.extend(lines)
    out.extend([rf"\end{{{env}}}", r"\endgroup"])
    return out


def render(sections, config):
    """Return a complete upLaTeX document; headers, titles and .tex entries are TeX."""
    settings = {
        "HEADER": config["header"],
        "TOP": config["top_margin"], "BOTTOM": config["bottom_margin"],
        "LEFT": config["left_margin"], "RIGHT": config["right_margin"],
    }
    preamble = re.sub(r"__(HEADER|TOP|BOTTOM|LEFT|RIGHT)__",
                      lambda match: settings[match[1]], PREAMBLE.lstrip())
    out = [preamble]
    for category, entries in sections:
        out.append(rf"\section{{{category}}}")
        for entry in entries:
            out.append(rf"\subsection{{{entry['title']}}}")
            if entry["ext"] == "tex":
                out.append(r"\vspace{9pt}")
                out.extend(entry["lines"])
            else:
                out.extend(_code(entry, len(out)))
    out.append(r"\end{document}")
    return "\n".join(out) + "\n"
