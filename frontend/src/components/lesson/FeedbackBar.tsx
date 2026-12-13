import type { AnswerResult } from "@/lib/api";
import type { Phase } from "@/stores/lessonReducer";
import { Button3D } from "@/components/ui/Button3D";
import { HintText } from "@/components/lesson/HintText";

const praise = (combo: number) => (combo >= 8 ? "Perfect!" : combo >= 6 ? "Excellent!" : combo >= 4 ? "Great!" : "Nicely done!");

interface Props {
  explain?: React.ReactNode;
  phase: Phase; result: AnswerResult | null; canCheck: boolean; busy: boolean; error: string | null;
  skip: boolean;   // only for audio types the device can't do (speak, listen_type)
  onCheck: () => void; onNext: () => void; onSkip: () => void;
}

export function FeedbackBar({ explain, phase, result, canCheck, busy, error, skip, onCheck, onNext, onSkip }: Props) {
  const show = phase === "feedback", ok = !!result?.correct;
  return (
    <footer role="region" aria-live="assertive" aria-label="Answer feedback" className="fixed inset-x-0 bottom-0 border-t-2 transition-colors duration-200"
      style={{ background: show ? (ok ? "var(--ok-bg)" : "var(--bad-bg)") : "var(--bg)", borderColor: "var(--border)", paddingBottom: "env(safe-area-inset-bottom)" }}>
      <div className="mx-auto flex max-w-[1000px] items-center justify-between gap-4 px-4 py-5 sm:px-6 sm:py-6">
        {show && result ? (
          <div className="min-w-0">
            <h2 className="text-xl font-extrabold sm:text-2xl" style={{ color: ok ? "var(--ok-fg)" : "var(--bad-fg)" }}>
              {ok ? praise(result.combo) : "Correct solution:"}
            </h2>
            {!ok && <p className="break-words" style={{ color: "var(--bad-fg)" }}><HintText text={result.correct_answer} /></p>}
            {result.flag === "typo" && <p style={{ color: "var(--yellow-shade)" }}>You have a typo.</p>}
            {result.explanation && <p className="mt-1 break-words text-sm" style={{ color: ok ? "var(--ok-fg)" : "var(--bad-fg)" }}>{result.explanation}</p>}
            {explain}
            {result.flag === "skipped" && <p className="text-sm">Skipped. No heart lost.</p>}
            {result.flag === "accent" && <p style={{ color: "var(--yellow-shade)" }}>Pay attention to the accents.</p>}
          </div>
        ) : (
          <div className="min-w-0">
            {error && <p role="alert" className="mb-1 text-sm font-extrabold" style={{ color: "var(--bad-fg)" }}>{error}</p>}
            {skip && (
              <>
                <Button3D variant="secondary" onClick={onSkip} disabled={busy}>Can't do this now</Button3D>
                <p className="mt-1 text-xs" style={{ color: "var(--muted)" }}>Skipping costs a heart, and the question comes back once.</p>
              </>
            )}
          </div>
        )}
        <Button3D key={show ? "next" : "check"} autoFocus={show} variant={show && !ok ? "danger" : "primary"} disabled={show ? false : !canCheck || busy} onClick={show ? onNext : onCheck}>
          {show ? "Continue" : "Check"}
        </Button3D>
      </div>
    </footer>
  );
}
