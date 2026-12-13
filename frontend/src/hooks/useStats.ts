"use client";
import { useEffect, useState } from "react";
import { useQuery, useQueryClient, type QueryClient } from "@tanstack/react-query";
import { api, type ApiError, type Me, type Path, type Stats } from "@/lib/api";

export const useMe = () => useQuery<Me, ApiError>({ queryKey: ["me"], queryFn: () => api.get<Me>("/me") });

export const useStats = () =>
  useQuery<Stats, ApiError>({ queryKey: ["stats"], queryFn: () => api.get<Stats>("/me/stats"), staleTime: 15_000, refetchInterval: 60_000 });

export function usePath() {
  const courseId = useMe().data?.active_course_id;
  return useQuery<Path, ApiError>({
    queryKey: ["path", courseId],
    queryFn: () => api.get<Path>(`/courses/${courseId}/path`),
    enabled: courseId != null,
  });
}

/** Everything a lesson can change. Call after complete/abandon. */
export const invalidateAfterLesson = (qc: QueryClient) =>
  ["stats", "path", "quests", "leaderboard", "profile"].forEach((k) => qc.invalidateQueries({ queryKey: [k] }));

/** Seconds until the next heart, ticked on the client; refetches stats when it hits 0. */
export function useHeartTimer(): number | null {
  const qc = useQueryClient();
  const { data, dataUpdatedAt } = useStats();
  const seconds = data?.seconds_to_next_heart ?? null;
  const [left, setLeft] = useState(seconds);
  useEffect(() => {
    setLeft(seconds);
    if (seconds == null) return;
    // Deadline based, so a throttled background tab does not drift.
    const end = dataUpdatedAt + seconds * 1000;
    const id = setInterval(() => {
      const next = Math.max(0, Math.ceil((end - Date.now()) / 1000));
      setLeft(next);
      if (next === 0) {
        clearInterval(id);
        qc.invalidateQueries({ queryKey: ["stats"] });
      }
    }, 1000);
    return () => clearInterval(id);
  }, [seconds, dataUpdatedAt, qc]);
  return left;
}
