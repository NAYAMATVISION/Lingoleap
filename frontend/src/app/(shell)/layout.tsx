import { DevPanel } from "@/components/ui/DevPanel";
import { Sidebar } from "@/components/ui/Sidebar";
import { RailCards, TopBar } from "@/components/ui/TopBar";

export default function Shell({ children }: { children: React.ReactNode }) {
  return (
    <div className="shell">
      <Sidebar />
      <aside className="shell-rail">
        <TopBar />
        <RailCards />
      </aside>
      <main className="shell-main">{children}</main>
      <DevPanel />
    </div>
  );
}
