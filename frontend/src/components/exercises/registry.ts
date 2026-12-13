import type { ComponentType } from "react";
import type { AnswerResult, ExerciseDTO, ExerciseType } from "@/lib/api";
import { recognitionSupported, ttsSupported } from "@/lib/tts";
import { ChoiceExercise } from "./Choice";
import { FillBlankExercise } from "./FillBlank";
import { ListenTypeExercise } from "./ListenType";
import { MatchPairsExercise } from "./MatchPairs";
import { SpeakExercise } from "./Speak";
import { TypeAnswerExercise } from "./TypeAnswer";
import { TranslateBankExercise } from "./WordBank";

/** Every exercise component implements this, so the player never needs to know concrete types. */
export interface ExerciseProps<A> {
  exercise: ExerciseDTO; value: A | null; onChange: (v: A | null) => void;
  disabled: boolean; result: AnswerResult | null;
}

export const REGISTRY: Record<ExerciseType, ComponentType<ExerciseProps<any>>> = {
  choice: ChoiceExercise, translate_bank: TranslateBankExercise, match_pairs: MatchPairsExercise,
  fill_blank: FillBlankExercise, type_answer: TypeAnswerExercise, listen_type: ListenTypeExercise, speak: SpeakExercise,
};

/**
 * Only audio types can be impossible on a device. There is no skip endpoint and `answer` must be for queue[0], so the
 * skip submits a deliberately wrong answer: it costs a heart and the question comes back once.
 */
export const CANT_ANSWER = "__skip__";
export function needsSkip(ex: ExerciseDTO | undefined, speakingOn: boolean): boolean {
  if (!ex) return false;
  if (ex.type === "speak") return !speakingOn || !recognitionSupported();
  if (ex.type === "listen_type") return !ttsSupported();
  return false;
}
