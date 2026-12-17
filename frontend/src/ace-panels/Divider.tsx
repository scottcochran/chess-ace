import { useRef } from "react";

interface Props {
  /** Between two columns, or under a row. */
  between: "columns" | "rows";
  label: string;
  value: number;
  min: number;
  max: number;
  step: number;
  /** How much the value changes for each pixel dragged. */
  perPixel: (divider: HTMLElement) => number;
  onChange: (value: number) => void;
  onReset: () => void;
}

/** A line that can be dragged, or moved with the arrow keys. Double-click resets it. */
export function Divider(props: Props) {
  const { between, label, value, min, max, step, perPixel, onChange, onReset } = props;
  const start = useRef<{ at: number; value: number; scale: number } | null>(null);
  const columns = between === "columns";
  const [less, more] = columns ? ["ArrowLeft", "ArrowRight"] : ["ArrowUp", "ArrowDown"];
  return (
    <div
      className={`ace-divider ${between}`}
      role="separator"
      tabIndex={0}
      aria-label={label}
      aria-orientation={columns ? "vertical" : "horizontal"}
      aria-valuenow={value}
      aria-valuemin={min}
      aria-valuemax={max}
      title="Drag to resize. Double-click to reset."
      onPointerDown={(event) => {
        if (event.button !== 0) return;
        event.currentTarget.setPointerCapture(event.pointerId);
        const at = columns ? event.clientX : event.clientY;
        start.current = { at, value, scale: perPixel(event.currentTarget) };
      }}
      onPointerMove={(event) => {
        const from = start.current;
        if (!from) return;
        const moved = (columns ? event.clientX : event.clientY) - from.at;
        if (moved) onChange(from.value + moved * from.scale);
      }}
      onPointerUp={() => (start.current = null)}
      onPointerCancel={() => (start.current = null)}
      onDoubleClick={onReset}
      onKeyDown={(event) => {
        if (event.key !== less && event.key !== more) return;
        event.preventDefault();
        onChange(value + (event.key === more ? step : -step));
      }}
    />
  );
}
