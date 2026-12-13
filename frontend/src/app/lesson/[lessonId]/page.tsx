"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { LessonPlayer } from "@/components/lesson/LessonPlayer";

export default function Page() {
  const id = Number(useParams<{ lessonId: string }>().lessonId);
  if (!Number.isInteger(id) || id < 1) {
    return (
      <main className="mx-auto max-w-[600px] p-6 text-center">
        <p className="card mb-6">That lesson link doesn't look right.</p>
        <Link href="/learn" className="btn3d">Back to path</Link>
      </main>
    );
  }
  return <LessonPlayer lessonId={id} />;
}
