"use client";
import { useQuery } from "@tanstack/react-query";
import { LeagueTable } from "@/components/gamification/LeagueTable";
import { api, type ApiError, type LeagueData } from "@/lib/api";

export default function Page() {
  const q = useQuery<LeagueData, ApiError>({ queryKey: ["leaderboard"], queryFn: () => api.get<LeagueData>("/leaderboard"), refetchInterval: 60_000 });
  if (q.isError) return <p role="alert" className="card mt-8 text-center">{q.error.message} <button className="underline" onClick={() => q.refetch()}>Try again</button></p>;
  if (!q.data) return <p className="card mt-8 text-center">Loading the league…</p>;
  return (
    <div className="mx-auto max-w-[600px] py-4">
      <h1 className="text-center text-3xl font-black">{q.data.tier.name} League</h1>
      <p className="mb-4 text-center" style={{ color: "var(--muted)" }}>You are #{q.data.my_rank} of {q.data.rows.length}</p>
      <LeagueTable data={q.data} />
    </div>
  );
}
