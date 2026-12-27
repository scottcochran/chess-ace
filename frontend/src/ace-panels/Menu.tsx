import { type ReactNode, type Ref, useEffect, useImperativeHandle, useRef } from "react";

interface Props {
  /** What the button shows. */
  label: ReactNode;
  /** The button's name for screen readers, when what it shows is a drawing. */
  name?: string;
  className?: string;
  children: ReactNode;
  ref?: Ref<{ focus: () => void }>;
}

/** Closes the menu that holds an element, and puts the focus back on the menu's button. */
export function closeMenu(inside: Element) {
  const menu = inside.closest<HTMLDetailsElement>("details.ace-menu");
  if (!menu) return;
  menu.open = false;
  menu.querySelector("summary")?.focus();
}

/** A button that opens a list of options. Closes on Escape, or when the user goes elsewhere. */
export function Menu({ label, name, className, children, ref }: Props) {
  const menu = useRef<HTMLDetailsElement>(null);
  useImperativeHandle(ref, () => ({
    focus: () => menu.current?.querySelector("summary")?.focus(),
  }));

  useEffect(() => {
    const close = (event: Event) => {
      if (!menu.current?.contains(event.target as Node)) menu.current?.removeAttribute("open");
    };
    document.addEventListener("pointerdown", close);
    document.addEventListener("focusin", close);
    return () => {
      document.removeEventListener("pointerdown", close);
      document.removeEventListener("focusin", close);
    };
  }, []);

  return (
    <details
      className={className ? `ace-menu ${className}` : "ace-menu"}
      ref={menu}
      onKeyDown={(event) => {
        if (event.key !== "Escape" || !menu.current!.open) return;
        event.stopPropagation();
        menu.current!.open = false;
        menu.current!.querySelector("summary")!.focus();
      }}
    >
      <summary aria-label={name} title={name}>
        {label}
      </summary>
      <div className="ace-menu-list">{children}</div>
    </details>
  );
}
