"use client";
import { use } from "react";
import { LessonPlayer } from "@/components/lesson/LessonPlayer";

export default function Page({ searchParams }: { searchParams: Promise<{ type?: string }> }) {
  const { type } = use(searchParams);
  return <LessonPlayer practice practiceType={type === "review" || type === "mistakes" ? type : "hearts"} />;
}
