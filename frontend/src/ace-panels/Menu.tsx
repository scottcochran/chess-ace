import { type ReactNode, type Ref, useEffect, useImperativeHandle, useRef } from "react";

interface Props {
  label: string;
  children: ReactNode;
  ref?: Ref<{ focus: () => void }>;
}

/** A button that opens a list of options. Closes on Escape, or when the user goes elsewhere. */
export function Menu({ label, children, ref }: Props) {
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
      className="ace-menu"
      ref={menu}
      onKeyDown={(event) => {
        if (event.key !== "Escape" || !menu.current!.open) return;
        event.stopPropagation();
        menu.current!.open = false;
        menu.current!.querySelector("summary")!.focus();
      }}
    >
      <summary>{label}</summary>
      <div className="ace-menu-list">{children}</div>
    </details>
  );
}
