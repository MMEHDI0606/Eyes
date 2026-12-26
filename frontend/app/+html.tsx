import { ScrollViewStyleReset } from 'expo-router/html';
import type { PropsWithChildren } from 'react';

const css = `
html { color-scheme: dark; background: #020202; }
:focus-visible { outline: 2px solid #ffffff; outline-offset: 2px; }
#dashboard { display: grid; grid-template-columns: minmax(0, 1fr); gap: 12px; }
/* With columns, the rising panel takes its height from the panels beside it and scrolls inside. */
@media (min-width: 1000px) {
  #dashboard { grid-template-columns: minmax(0, 5fr) minmax(0, 4fr); }
  #rising { grid-row: 1 / span 4; contain: size; min-height: 640px; }
}
@media (min-width: 1600px) {
  #dashboard { grid-template-columns: minmax(0, 5fr) minmax(0, 4fr) minmax(0, 4fr); }
  #rising { grid-row: 1 / span 2; }
  #wire > :last-child, #events > :last-child { height: 0; min-height: 360px; max-height: none; }
}
`;

export default function Root({ children }: PropsWithChildren) {
  return (
    <html lang="en">
      <head>
        <meta charSet="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1, shrink-to-fit=no" />
        <ScrollViewStyleReset />
        <style dangerouslySetInnerHTML={{ __html: css }} />
      </head>
      <body>{children}</body>
    </html>
  );
}
