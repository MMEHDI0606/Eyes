import { ScrollViewStyleReset } from 'expo-router/html';
import type { PropsWithChildren } from 'react';

import { color } from '@/constants/theme';

const LATIN =
  'U+0-FF, U+131, U+152-153, U+2BC, U+2C6, U+2DA, U+2DC, U+2013-2014, U+2018-201E, U+2022, U+2026, U+2032-2033, U+2039-203A, U+2044, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215';
const LATIN_EXT =
  'U+100-130, U+132-151, U+154-17E, U+218-21B, U+237, U+1E80-1E85, U+1E9E, U+1EF2-1EF3, U+2020';

// The files are cut by script; a browser fetches one only when a page has text in its range.
const fontFaces = (
  [
    ['Besley', 'besley', '400 900'],
    ['Schibsted Grotesk', 'schibsted-grotesk', '400 900'],
    ['Red Hat Mono', 'red-hat-mono', '300 700'],
  ] as const
)
  .flatMap(([family, file, weight]) =>
    [
      ['latin', LATIN],
      ['latin-ext', LATIN_EXT],
    ].map(
      ([script, range]) => `@font-face {
  font-family: '${family}'; font-weight: ${weight}; font-display: swap;
  src: url('${process.env.EXPO_BASE_URL ?? ''}/fonts/${file}-${script}.woff2') format('woff2');
  unicode-range: ${range};
}`,
    ),
  )
  .join('\n');

const css = `
${fontFaces}
html { color-scheme: dark; background: ${color.background}; }
::selection { background: #ffffff; color: ${color.background}; }
:focus-visible { outline: 2px solid currentColor; outline-offset: 3px; }

#root a { text-decoration-thickness: 1px; text-underline-offset: 0.2em; transition: text-decoration-color 200ms; }
#root a:hover { text-decoration-color: currentColor; }
#root [role=button], #root button { transition: border-color 200ms; }
#root [role=button]:hover, #root button:hover { border-color: ${color.text}; }

#root header, #root main, #root footer { padding-inline: max(20px, calc(50% - 660px)); }
#root h1 { font-size: clamp(2rem, 5.2vw, 4.5rem); line-height: 1.05; letter-spacing: -0.025em; text-wrap: balance; }

/* The Live page is a dashboard: wider than the other pages, with less air. */
#root main:has(#dashboard) { gap: 16px; padding-top: 24px; padding-bottom: 48px; }
#root #overview h1 { font-size: 1.75rem; line-height: 1.2; letter-spacing: -0.02em; }
#dashboard { display: grid; grid-template-columns: minmax(0, 1fr); gap: 12px; }
#dashboard > * { max-height: 460px; }
#dashboard > #rising, #dashboard > #events { max-height: 720px; }

@media (min-width: 640px) {
  #root header { position: sticky; top: 0; z-index: 10; }
  #root :has(> * > header) { scroll-padding-top: 88px; }
}
@media (min-width: 768px) {
  #root header, #root main, #root footer { padding-inline: max(40px, calc(50% - 660px)); }
}
@media (min-width: 760px) {
  #dashboard { grid-template-columns: repeat(2, minmax(0, 1fr)); grid-template-areas: "events events" "rising rising" "gaps wire" "sources sources"; }
  #rising { grid-area: rising; } #gaps { grid-area: gaps; } #wire { grid-area: wire; }
  #events { grid-area: events; } #sources { grid-area: sources; }
  #dashboard > #gaps, #dashboard > #wire { height: 460px; }
}
@media (min-width: 1100px) {
  #root :has(> main #dashboard) > :is(header, main, footer) { padding-inline: max(24px, calc(50% - 860px)); }
  #dashboard { grid-template-columns: repeat(3, minmax(0, 1fr)); grid-template-areas: "events events rising" "gaps wire sources"; }
  #dashboard > #rising, #dashboard > #events { height: 760px; max-height: none; }
  #dashboard > #sources { height: 460px; }
}
`;

export default function Root({ children }: PropsWithChildren) {
  return (
    <html lang="en">
      <head>
        <meta charSet="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1, shrink-to-fit=no" />
        <meta name="theme-color" content={color.background} />
        <ScrollViewStyleReset />
        <style dangerouslySetInnerHTML={{ __html: css }} />
      </head>
      <body>{children}</body>
    </html>
  );
}
