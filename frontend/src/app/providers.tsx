"use client";
import { useEffect, useState } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ToastProvider } from "@/components/gamification/Toasts";
import { PwaSupport } from "@/components/ui/PwaSupport";
import { useMe } from "@/hooks/useStats";

/** Applies the saved theme ("system" follows the OS) and the reduce-motion setting to <html>. */
function ThemeApplier() {
  const settings = useMe().data?.settings;
  const theme = settings?.theme, reduce = settings?.reduce_motion;
  useEffect(() => {
    if (reduce === undefined) return;
    document.documentElement.dataset.reduceMotion = String(reduce);
  }, [reduce]);
  useEffect(() => {
    if (!theme) return;
    const mq = window.matchMedia("(prefers-color-scheme: dark)");
    const apply = () => {
      const dark = theme === "dark" || (theme === "system" && mq.matches);
      if (dark) document.documentElement.dataset.theme = "dark"; else delete document.documentElement.dataset.theme;
    };
    apply();
    mq.addEventListener("change", apply);
    return () => mq.removeEventListener("change", apply);
  }, [theme]);
  return null;
}

export function Providers({ children }: { children: React.ReactNode }) {
  const [client] = useState(() => new QueryClient({ defaultOptions: { queries: { retry: 1 } } }));
  return (
    <QueryClientProvider client={client}>
      <ToastProvider>
        <ThemeApplier />
        <PwaSupport />
        {children}
      </ToastProvider>
    </QueryClientProvider>
  );
}
