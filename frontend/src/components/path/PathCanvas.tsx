"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { Mascot } from "@/components/mascot/Mascot";
import type { Unit } from "@/lib/api";
import { SkillNode } from "./SkillNode";
import { SkillPopover } from "./SkillPopover";
import { UnitBanner } from "./UnitBanner";

const OFFSETS = [0, 40, 66, 40, 0, -40, -66, -40]; // px, repeats every 8 nodes

export function PathCanvas({ units }: { units: Unit[] }) {
  const [activeId, setActiveId] = useState(units[0]?.id);
  const [openId, setOpenId] = useState<number | null>(null);
  const close = useCallback(() => setOpenId(null), []);
  const refs = useRef<Record<number, HTMLElement | null>>({});

  // Swap the sticky banner as each unit passes a trigger line near the top.
  useEffect(() => {
    const io = new IntersectionObserver(
      (entries) => entries.forEach((e) => e.isIntersecting && setActiveId(Number((e.target as HTMLElement).dataset.unit))),
      { rootMargin: "-140px 0px -70% 0px" });
    Object.values(refs.current).forEach((el) => el && io.observe(el));
    return () => io.disconnect();
  }, [units]);

  const active = units.find((u) => u.id === activeId) ?? units[0];
  if (!active) return <p className="card mt-8 text-center">No lessons in this course yet.</p>;

  let n = 0; // global node counter keeps the wave continuous across units
  return (
    <div>
      <UnitBanner unit={active} />
      {units.map((u, i) => (
        <section key={u.id} data-unit={u.id} ref={(el) => { refs.current[u.id] = el; }} aria-label={`Unit ${u.position}`}>
          {i > 0 && (
            <h2 className="mt-4 border-t-2 pt-6 text-center text-lg font-black" style={{ borderColor: "var(--border)", color: "var(--muted)" }}>
              {u.title}
            </h2>
          )}
          <ol className="flex flex-col items-center gap-5 py-10">
            {u.skills.map((s) => {
              const offset = OFFSETS[n++ % OFFSETS.length];
              const open = openId === s.id;
              return (
                // relative + left (not transform) so the popover's z-index is not trapped in the li
                <li key={s.id} className={`relative ${s.is_current ? "mt-4" : ""}`} style={{ left: offset }}>
                  <SkillNode skill={s} open={open} onToggle={() => setOpenId(open ? null : s.id)} />
                  {s.is_current && (
                    <Mascot size={96} className={`pointer-events-none absolute top-0 ${offset > 0 ? "right-full mr-4" : "left-full ml-4"}`} />
                  )}
                  {open && <SkillPopover skill={s} offset={offset} onClose={close} />}
                </li>
              );
            })}
          </ol>
        </section>
      ))}
    </div>
  );
}
