/** Which build this is, shown after the page's title. */

declare const __ACE_VERSION__: string;
declare const __ACE_BUILT__: string;

/** Such as "v0.3.0 · built 2026-12-21 19:40 UTC", or "v0.3.0-14-g33ad0af · built …" between releases. */
export const VERSION = `${__ACE_VERSION__} · built ${__ACE_BUILT__}`;

export function Version() {
  return (
    <span className="version" title="The release this page was built from, and when it was built">
      {__ACE_VERSION__}
      <span className="built"> · built {__ACE_BUILT__}</span>
    </span>
  );
}
