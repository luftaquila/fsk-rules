#show: doc => fsk-style(
$if(title)$
  title: [$title$],
$endif$
$if(year)$
  year: [$year$],
$endif$
$if(subtitle)$
  subtitle: [$subtitle$],
$endif$
$if(label)$
  label: [$label$],
$endif$
$if(logo)$
  logo: "$logo$",
$endif$
$if(date)$
  date: [$date$],
$endif$
$if(lang)$
  lang: "$lang$",
$endif$
$if(toc)$
  toc: true,
$endif$
$if(toc-title)$
  toc-title: [$toc-title$],
$endif$
$if(toc-depth)$
  toc-depth: $toc-depth$,
$endif$
  doc,
)
