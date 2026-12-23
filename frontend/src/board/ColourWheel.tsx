import { type CSSProperties, type KeyboardEvent, type PointerEvent, useRef } from "react";
import type { Hsv } from "./themes";

interface Props {
  /** What the wheel is choosing, for people who cannot see it. */
  label: string;
  colour: Hsv;
  onChange: (colour: Hsv) => void;
}

/**
 * A colour wheel. The angle from the top, clockwise, is the hue, and the distance from the middle is how strong
 * the colour is. The slider under it is the brightness. The arrow keys move the mark when the wheel has the focus.
 */
export function ColourWheel({ label, colour, onChange }: Props) {
  const wheel = useRef<HTMLDivElement>(null);
  const { hue, saturation, value } = colour;

  const pick = (event: PointerEvent) => {
    const box = wheel.current!.getBoundingClientRect();
    const [x, y] = [event.clientX - box.left - box.width / 2, event.clientY - box.top - box.height / 2];
    onChange({
      hue: ((Math.atan2(x, -y) * 180) / Math.PI + 360) % 360,
      saturation: Math.min(1, Math.hypot(x, y) / (box.width / 2)),
      value,
    });
  };

  const nudge = (event: KeyboardEvent) => {
    const step = { ArrowLeft: [-5, 0], ArrowRight: [5, 0], ArrowUp: [0, 0.05], ArrowDown: [0, -0.05] }[event.key];
    if (!step) return;
    event.preventDefault();
    onChange({
      hue: (hue + step[0]! + 360) % 360,
      saturation: Math.min(1, Math.max(0, saturation + step[1]!)),
      value,
    });
  };

  const angle = (hue * Math.PI) / 180;
  const mark = {
    left: `${50 + 50 * saturation * Math.sin(angle)}%`,
    top: `${50 - 50 * saturation * Math.cos(angle)}%`,
  };

  return (
    <div className="colour-wheel-box">
      <div
        ref={wheel}
        className="colour-wheel"
        role="group"
        tabIndex={0}
        aria-label={`${label}: hue ${Math.round(hue)} degrees, strength ${Math.round(saturation * 100)}%. Arrow keys change them.`}
        style={{ "--wheel-shade": 1 - value } as CSSProperties}
        onPointerDown={(event) => {
          event.currentTarget.setPointerCapture(event.pointerId);
          pick(event);
        }}
        onPointerMove={(event) => {
          if (event.currentTarget.hasPointerCapture(event.pointerId)) pick(event);
        }}
        onKeyDown={nudge}
      >
        <span className="colour-wheel-mark" style={mark} />
      </div>
      <label className="colour-wheel-bright">
        Brightness
        <input
          type="range"
          min={0}
          max={100}
          value={Math.round(value * 100)}
          onChange={(event) => onChange({ hue, saturation, value: Number(event.target.value) / 100 })}
        />
      </label>
    </div>
  );
}
