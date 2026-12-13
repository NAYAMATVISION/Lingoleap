// Every failed call throws ApiError: the backend's {"error": {...}} object.
export type ApiError = { code: string; message: string; details: Record<string, unknown> };

async function request<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`/api/v1${path}`, {
      method,
      credentials: "include",
      headers: body === undefined ? undefined : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw { code: "NETWORK", message: "Can't reach the server.", details: {} } satisfies ApiError;
  }
  const data = await res.json().catch(() => null);
  if (res.status === 401 && ["NOT_AUTHENTICATED", "UNKNOWN_USER"].includes(data?.error?.code) && typeof window !== "undefined") {
    const here = window.location.pathname;
    if (!["/login", "/register", "/forgot", "/reset"].includes(here)) window.location.assign(`/login?next=${encodeURIComponent(here + window.location.search)}`);
  }
  if (!res.ok || data === null) {
    throw (data?.error ?? { code: `HTTP_${res.status}`, message: "Can't reach the server.", details: {} }) as ApiError;
  }
  return data as T;
}

export const api = {
  get: <T>(path: string) => request<T>(path),
  post: <T>(path: string, body?: unknown) => request<T>(path, "POST", body),
  patch: <T>(path: string, body?: unknown) => request<T>(path, "PATCH", body),
  del: <T>(path: string, body?: unknown) => request<T>(path, "DELETE", body),
};

export type Me = {
  id: number; username: string; display_name: string; avatar_seed: string; timezone: string; email: string | null; country: string | null; is_demo: boolean;
  daily_goal_xp: number; active_course_id: number | null;
  settings: { sound_on: boolean; haptics_on: boolean; theme: string; reduce_motion: boolean; speaking_on: boolean };
};
export type Stats = {
  hearts: number; seconds_to_next_heart: number | null;
  streak: { count: number; state: "none" | "safe" | "at_risk" | "protected" | "lost" };
  total_xp: number; gems: number; xp_today: number; goal: number;
};
export type SkillStatus = "locked" | "available" | "in_progress" | "completed" | "legendary";
export type Skill = {
  id: number; unit_id: number; title: string; icon: string; status: SkillStatus;
  level: number; max_level: number; lessons_done: number; lessons_per_level: number;
  ring_fraction: number; is_current: boolean; cracked: boolean; next_lesson_id: number | null;
};
export type Unit = { id: number; position: number; title: string; description: string; theme_color: string; skills: Skill[] };
export type Path = { course_id: number; units: Unit[]; current_skill_id: number | null; next_lesson_id: number | null };

// Lesson attempts: shapes mirror the backend responses.
export type ExerciseType = "choice" | "translate_bank" | "match_pairs" | "fill_blank" | "type_answer" | "listen_type" | "speak";
export type ChoiceOption = { id: string; text: string; image?: string | null };
export type ExercisePayload = {
  kind: ExerciseType;
  prompt?: string; choices?: ChoiceOption[];                       // choice, fill_blank
  source_text?: string; bank?: string[];                           // translate_bank
  left?: string[]; right?: string[]; pairs?: [string, string][];   // match_pairs
  before?: string; after?: string; hint?: string | null;           // fill_blank
  audio_text?: string | null;                                      // type_answer, listen_type, speak
};
export type ExerciseDTO = { id: number; type: ExerciseType; payload: ExercisePayload };
export type StartResult = {
  attempt_id: number; hearts: number; seconds_to_next_heart: number | null; progress: number;
  base_len: number; combo: number; queue: number[]; exercises: ExerciseDTO[];
};
export type AnswerResult = {
  correct: boolean; flag: string | null; correct_answer: string; hearts: number; seconds_to_next_heart: number | null;
  combo: number; progress: number; requeued: boolean; status: string; explanation: string | null; queue: number[];
};
export type CompleteResult = {
  xp: { total: number; lines: { label: string; xp: number }[] }; accuracy: number; duration_ms: number;
  streak: { count: number; extended: boolean }; skill: { id: number; level: number; lessons_done: number; leveled_up: boolean };
  unlocked_skill_ids: number[]; achievements: unknown[]; quests: unknown[]; league: LeagueChange | null;
  goal_hit: boolean; xp_today: number; already_completed: boolean;
};

// Agent 8: league, quests, achievements, profile, shop.
export type LeagueChange = { tier: string; title: string; name: string; rank_before: number; rank_after: number; weekly_xp: number; zone: Zone };
export type Zone = "promotion" | "demotion" | "safe";
export type LeagueRow = { rank: number; user_id: number; username: string; display_name: string; avatar_seed: string; weekly_xp: number; is_me: boolean; is_bot: boolean; zone: Zone };
export type LeagueData = { tier: { rank: number; name: string }; tiers: string[]; ends_at: string; seconds_left: number; promote: number; demote: number; my_rank: number; rows: LeagueRow[] };
export type QuestDTO = { id: number; code: string; title: string; metric: string; progress: number; target: number; reward_gems: number; completed: boolean; claimed: boolean };
export type QuestsData = { date: string; seconds_left: number; quests: QuestDTO[] };
export type AchievementDTO = { code: string; title: string; description: string; icon: string; tiers: number[]; tier: number; progress: number; next_target: number | null; unlocked_at: string | null };
export type ProfileData = {
  username: string; display_name: string; avatar_seed: string; is_me: boolean; joined: string;
  stats: { total_xp: number; streak: number; streak_state: string; longest_streak: number; lessons: number; perfect_lessons: number; league: string | null };
  heatmap: { date: string; xp: number }[]; achievements: AchievementDTO[];
};
export type ShopData = { gems: number; streak_freezes: number; hearts: number; items: { id: string; title: string; cost: number; description: string; available?: boolean }[] };

// Insights and tap-to-translate vocabulary.
export type InsightsData = {
  xp_per_day: { date: string; xp: number }[];
  skills: { skill_id: number; title: string; answers: number; accuracy: number }[];
  weakest_words: { lemma: string; translation: string; lapses: number; strength: number }[];
  forecast: { avg_daily_xp: number; goal: number; goal_days_last_7: number; projected_week_xp: number; on_track: boolean; xp_to_next_thousand: number; days_to_next_thousand: number | null };
};
export type HintWord = { lemma: string; translation: string; pos: string | null };
