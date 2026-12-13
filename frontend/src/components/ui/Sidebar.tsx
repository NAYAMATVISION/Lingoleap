"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useMe } from "@/hooks/useStats";

const ICONS = {
  learn: "M3 11 12 3l9 8v10h-6v-6H9v6H3Z",
  practice: "M2 9h3V6h3v5h8V6h3v3h3v6h-3v3h-3v-5H8v5H5v-3H2Z",
  leagues: "M6 3h12v2h3v3a4 4 0 0 1-4 4 6 6 0 0 1-4 3v3h3v3H8v-3h3v-3a6 6 0 0 1-4-3 4 4 0 0 1-4-4V5h3Z",
  quests: "M5 2h2v2h13l-3 5 3 5H7v8H5Z",
  profile: "M12 3a5 5 0 1 1 0 10 5 5 0 0 1 0-10ZM3 22c0-4 4-7 9-7s9 3 9 7Z",
  insights: "M4 20V10h4v10Zm6 0V4h4v16Zm6 0v-7h4v7Z",
  shop: "M5 7h14l1 15H4ZM8 7a4 4 0 0 1 8 0h-2a2 2 0 0 0-4 0Z",
  settings: "M10 2h4l1 3 3 2 3-1 2 4-3 2v0l3 2-2 4-3-1-3 2-1 3h-4l-1-3-3-2-3 1-2-4 3-2-3-2 2-4 3 1 3-2ZM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6Z",
};

export function Sidebar() {
  const path = usePathname();
  const username = useMe().data?.username ?? "maya";
  // [href, label, icon, shown in the mobile tab bar]
  const links: [string, string, keyof typeof ICONS, boolean][] = [
    ["/learn", "Learn", "learn", true],
    ["/practice", "Practice", "practice", true],
    ["/leaderboards", "Leagues", "leagues", true],
    ["/quests", "Quests", "quests", true],
    ["/insights", "Insights", "insights", false],
    ["/shop", "Shop", "shop", false],
    [`/profile/${username}`, "Profile", "profile", true],
    ["/settings", "Settings", "settings", false],
  ];
  return (
    <nav className="side" aria-label="Main">
      <Link href="/learn" className="side-logo" aria-label="LingoLeap home">
        <span className="grid h-10 w-10 place-items-center rounded-xl text-2xl font-black text-white" style={{ background: "var(--green)" }}>L</span>
        <span className="side-label text-2xl font-black" style={{ color: "var(--green)" }}>lingoleap</span>
      </Link>
      {links.map(([href, label, icon, mobile]) => (
        <Link key={label} href={href} title={label} className={`side-link ${mobile ? "" : "side-extra"}`}
          aria-current={path.startsWith(href) ? "page" : undefined}>
          <svg viewBox="0 0 24 24" width="28" height="28" fill="currentColor" fillRule="evenodd" aria-hidden><path d={ICONS[icon]} /></svg>
          <span className="side-label">{label}</span>
          <span className="sr-only min-[1280px]:hidden">{label}</span>
        </Link>
      ))}
    </nav>
  );
}
