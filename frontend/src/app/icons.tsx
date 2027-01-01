/** Small drawings for buttons. Each is hidden from screen readers: the button carries the name. */

import type { ReactNode } from "react";

function Icon({ children, filled }: { children: ReactNode; filled?: boolean }) {
  return (
    <svg
      className="icon"
      viewBox="0 0 20 20"
      width="18"
      height="18"
      fill={filled ? "currentColor" : "none"}
      stroke={filled ? "none" : "currentColor"}
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {children}
    </svg>
  );
}

export const StartIcon = () => (
  <Icon filled>
    <rect x="3.5" y="4" width="2.2" height="12" rx="1" />
    <path d="M16 4.9v10.2a.8.8 0 0 1-1.25.66L7.4 10.66a.8.8 0 0 1 0-1.32l7.35-5.1A.8.8 0 0 1 16 4.9Z" />
  </Icon>
);

export const BackIcon = () => (
  <Icon filled>
    <path d="M14.5 4.9v10.2a.8.8 0 0 1-1.25.66L5.9 10.66a.8.8 0 0 1 0-1.32l7.35-5.1a.8.8 0 0 1 1.25.66Z" />
  </Icon>
);

export const ForwardIcon = () => (
  <Icon filled>
    <path d="M5.5 4.9v10.2a.8.8 0 0 0 1.25.66l7.35-5.1a.8.8 0 0 0 0-1.32l-7.35-5.1a.8.8 0 0 0-1.25.66Z" />
  </Icon>
);

export const EndIcon = () => (
  <Icon filled>
    <rect x="14.3" y="4" width="2.2" height="12" rx="1" />
    <path d="M4 4.9v10.2a.8.8 0 0 0 1.25.66l7.35-5.1a.8.8 0 0 0 0-1.32l-7.35-5.1A.8.8 0 0 0 4 4.9Z" />
  </Icon>
);

export const DrawIcon = () => (
  <Icon>
    <path d="m12.5 4.5 3 3M4 16l.7-3.7 8.6-8.6a1.4 1.4 0 0 1 2 0l1 1a1.4 1.4 0 0 1 0 2l-8.6 8.6L4 16Z" />
  </Icon>
);

export const ClearIcon = () => (
  <Icon>
    <path d="M8.5 16.5h8M5.6 16.5l-2.3-2.3a1.4 1.4 0 0 1 0-2l7.9-7.9a1.4 1.4 0 0 1 2 0l3.4 3.4a1.4 1.4 0 0 1 0 2l-6.8 6.8H5.6ZM7.5 8l5 5" />
  </Icon>
);

export const AttacksIcon = () => (
  <Icon>
    <path d="M4 16 15.5 4.5m0 0H10m5.5 0V10" />
  </Icon>
);

export const ControlIcon = () => (
  <Icon>
    <path d="M3.5 3.5h13v13h-13zM7 7h6v6H7z" />
  </Icon>
);

/** Three upright bars, each filled to its own height. */
export const EvalIcon = () => (
  <Icon>
    <path d="M4 3.5h3v13H4zM8.5 3.5h3v13h-3zM13 3.5h3v13h-3zM4 9h3M8.5 11h3M13 7h3" />
  </Icon>
);

/** Three lines: the button that opens the page's menu. */
export const MenuIcon = () => (
  <Icon>
    <path d="M3.5 5.5h13M3.5 10h13M3.5 14.5h13" />
  </Icon>
);

export const FlipIcon = () => (
  <Icon>
    <path d="M6 3.5v13m0 0-3-3m3 3 3-3M14 16.5v-13m0 0-3 3m3-3 3 3" />
  </Icon>
);

export const FilesIcon = () => (
  <Icon>
    <path d="M3 6.5A1.5 1.5 0 0 1 4.5 5h3.2l1.6 1.8h6.2A1.5 1.5 0 0 1 17 8.3v6.2a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 3 14.5v-8Z" />
  </Icon>
);

/** The app's mark: a knight on a rounded square. */
export const Logo = () => (
  <span className="mark" aria-hidden="true">
    ♞
  </span>
);
