// Bangla first, English beside it. Reason codes come from src/match/matcher.py and src/engine/invariants.py.
// The words live in i18n.json, which the Telegram bot (src/api/telegram_bot.py) reads too: one wording everywhere.
import strings from "./i18n.json";

export type Verdict =
  | "VERIFIED"
  | "MATCHES_OFFICIAL"
  | "NOT_CURRENT"
  | "ALTERED"
  | "NOT_FOUND"
  | "CANT_VERIFY";

type Tone = "green" | "amber" | "red" | "grey";
type Words = { bn: string; en: string };

export const VERDICTS = strings.VERDICTS as Record<Verdict, Words & { tone: Tone; icon: string }>;

// A screenshot whose official notice was found but whose words differ somewhere: Asol makes no claim either way,
// it shows the evidence (the official notice, its source, and every place the copy differs).
export const FOUND_COMPARE = strings.FOUND_COMPARE as Words & { tone: "grey"; icon: string };

export const REASONS: Record<string, Words> = strings.REASONS;

export const FLAGS: Record<string, Words> = strings.FLAGS;

// What a green verdict means, and what it never means: under every result, and in the bot's help.
export const MEANING: Words = strings.MEANING;

// Where the notices come from, under every page (plan §9.5: source attribution in the UI footer).
export const SOURCES: Words = strings.SOURCES;
