"use client";
import { useEffect, useRef } from "react";
import { useRouter } from "next/navigation";
import { Button3D } from "@/components/ui/Button3D";
import { useHeartTimer, useStats } from "@/hooks/useStats";
import type { Skill } from "@/lib/api";
import { duration } from "@/lib/format";

/** `offset` is the node's sideways shift, so the card stays centred in the column while the arrow follows the node. */
export function SkillPopover({ skill, offset, onClose }: { skill: Skill; offset: number; onClose: () => void }) {
  const ref = useRef<HTMLDivElement>(null);
  const router = useRouter();
  const hearts = useStats().data?.hearts;
  const wait = useHeartTimer();
  const locked = skill.status === "locked";
  const maxed = !locked && skill.next_lesson_id == null;
  const noHearts = hearts === 0;

  useEffect(() => {
    const node = ref.current?.parentElement;
    ref.current?.scrollIntoView({ block: "nearest", behavior: "smooth" });
    const outside = (e: PointerEvent) => !node?.contains(e.target as Node) && onClose();
    const esc = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      node?.querySelector("button")?.focus();
      onClose();
    };
    document.addEventListener("pointerdown", outside);
    document.addEventListener("keydown", esc);
    return () => {
      document.removeEventListener("pointerdown", outside);
      document.removeEventListener("keydown", esc);
    };
  }, [onClose]);

  const solid = locked ? "var(--locked)" : "var(--green)";
  return (
    <div ref={ref} role="dialog" aria-label={skill.title} className="absolute top-full z-20 mt-3 rounded-2xl p-4"
      style={{ left: `calc(50% - ${offset}px)`, transform: "translateX(-50%)", width: "min(280px, calc(100vw - 32px))", scrollMarginBottom: "calc(var(--tabbar-h) + 16px)", background: solid, color: locked ? "var(--muted)" : "#fff" }}>
      <span aria-hidden className="absolute -top-2 h-4 w-4 rotate-45" style={{ left: `calc(50% + ${offset}px - 8px)`, background: solid }} />
      <h3 className="text-lg font-black">{skill.title}</h3>
      {locked ? (
        <p className="mt-1 text-sm">Complete the skills above to unlock this one.</p>
      ) : maxed ? (
        <p className="mt-1 text-sm">All {skill.max_level} levels done. Keep them fresh on the Practice tab.</p>
      ) : (
        <>
          <p className="mt-1 text-sm">
            Level {skill.level + 1} of {skill.max_level}, lesson {skill.lessons_done + 1} of {skill.lessons_per_level}
          </p>
          {noHearts && <p className="mt-1 text-sm">You're out of hearts.{wait ? ` Next one in ${duration(wait)}.` : ""}</p>}
          <Button3D variant="secondary" className="mt-3 w-full" style={{ color: "var(--green-shade)" }} disabled={noHearts}
            onClick={() => router.push(`/lesson/${skill.next_lesson_id}`)}>
            Start +10 XP
          </Button3D>
        </>
      )}
    </div>
  );
}
