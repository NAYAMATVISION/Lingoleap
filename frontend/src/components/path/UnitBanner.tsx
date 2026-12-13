import type { Unit } from "@/lib/api";

export function UnitBanner({ unit }: { unit: Unit }) {
  return (
    <header className="sticky z-10 -mx-4 px-4 pt-4 pb-1" style={{ top: "var(--topbar-h)", background: "var(--bg)" }}>
      <div className="rounded-2xl p-4 text-white"
        style={{ background: unit.theme_color, boxShadow: `0 4px 0 color-mix(in srgb, ${unit.theme_color} 80%, #000)` }}>
        <h1 className="text-xl font-black">Unit {unit.position}: {unit.title}</h1>
        <p className="text-sm">{unit.description}</p>
      </div>
    </header>
  );
}
