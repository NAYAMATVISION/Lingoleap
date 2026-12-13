"use client";
import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { api, type ApiError, type HintWord } from "@/lib/api";
import { hintKey } from "@/lib/hints";
import { useMe } from "@/hooks/useStats";

/** The course vocabulary, fetched once and kept. Used by <HintText> for tap-to-translate. */
export function useHints(): Map<string, HintWord> | null {
  const courseId = useMe().data?.active_course_id;
  const q = useQuery<HintWord[], ApiError>({
    queryKey: ["hints", courseId], queryFn: () => api.get<HintWord[]>(`/courses/${courseId}/hints`),
    enabled: courseId != null, staleTime: Infinity, retry: false,
  });
  return useMemo(() => (q.data ? new Map(q.data.map((h) => [hintKey(h.lemma), h])) : null), [q.data]);
}
