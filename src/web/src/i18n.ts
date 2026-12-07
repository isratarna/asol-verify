// Bangla first, English beside it. Reason codes come from src/match/matcher.py and src/engine/invariants.py.

export type Verdict =
  | "VERIFIED"
  | "MATCHES_OFFICIAL"
  | "NOT_CURRENT"
  | "ALTERED"
  | "NOT_FOUND"
  | "CANT_VERIFY";

export const VERDICTS: Record<Verdict, { bn: string; en: string; tone: "green" | "amber" | "red" | "grey"; icon: string }> = {
  VERIFIED: { bn: "যাচাইকৃত", en: "Verified", tone: "green", icon: "✅" },
  MATCHES_OFFICIAL: { bn: "সরকারি নোটিশের সাথে মিলেছে", en: "Matches official", tone: "green", icon: "✅" },
  NOT_CURRENT: { bn: "আসল, তবে এখন কার্যকর নয়", en: "Genuine, but not current", tone: "amber", icon: "🟡" },
  ALTERED: { bn: "পরিবর্তিত", en: "Altered", tone: "red", icon: "🔴" },
  NOT_FOUND: { bn: "সরকারি রেকর্ডে নেই", en: "Not found", tone: "red", icon: "🔴" },
  CANT_VERIFY: { bn: "যাচাই করা যাচ্ছে না", en: "Can't verify", tone: "grey", icon: "⚪" },
};

// A screenshot whose official notice was found but whose words differ somewhere: Asol makes no claim either way,
// it shows the evidence (the official notice, its source, and every place the copy differs).
export const FOUND_COMPARE = {
  bn: "দাপ্তরিক নোটিশ পাওয়া গেছে — নিজে মিলিয়ে দেখুন",
  en: "Official notice found — compare it yourself",
  tone: "grey" as const,
  icon: "🔎",
};

export const REASONS: Record<string, { bn: string; en: string }> = {
  EXACT_LOGGED_BYTES: {
    bn: "এটি হুবহু সেই ফাইল যা দপ্তর প্রকাশ করেছে এবং লগে আছে।",
    en: "This is exactly the file the office published, and it is in the log.",
  },
  ALL_CRITICAL_FIELDS_IDENTICAL: {
    bn: "স্মারক নম্বর, তারিখ ও সব সংখ্যা দাপ্তরিক নোটিশের সাথে হুবহু মিলেছে। নিচে দাপ্তরিক লেখা দেখুন।",
    en: "The memo number, dates and every number are identical to the official notice. Compare with the official text below.",
  },
  CRITICAL_WORDS_DIFFER: {
    bn: "দাপ্তরিক নোটিশের সাথে মেলে, কিন্তু নিচের শব্দ/সংখ্যাগুলো বদলানো হয়েছে।",
    en: "It matches an official notice, except for the words and numbers below.",
  },
  POSSIBLE_DIFFERENCE_COMPARE_YOURSELF: {
    bn: "সম্ভাব্য পার্থক্য আছে, কিন্তু ছবিটি পরিষ্কার পড়া যায়নি। নিচের শব্দগুলো নিজে মিলিয়ে দেখুন।",
    en: "There may be a difference, but the image could not be read clearly. Compare these words yourself.",
  },
  WORDS_DIFFER_COMPARE_YOURSELF: {
    bn: "কিছু শব্দ দাপ্তরিক লেখা থেকে আলাদা। নিচে মিলিয়ে দেখুন।",
    en: "Some words differ from the official text. Compare them below.",
  },
  MONITORED_ISSUER_HAS_NO_SUCH_NOTICE: {
    bn: "এই দপ্তরের প্রকাশিত নোটিশ আমরা নজরে রাখি, কিন্তু এমন কোনো নোটিশ তাদের রেকর্ডে নেই।",
    en: "We monitor this office's notices, and it has published no such notice.",
  },
  MATCHES_A_NOTICE_HELD_FOR_REVIEW: {
    bn: "একটি সংগৃহীত নোটিশের সাথে মেলে যা এখনো যাচাইয়ের অপেক্ষায় আছে।",
    en: "It matches a collected notice that is still waiting for review.",
  },
  ISSUER_NOT_MONITORED: { bn: "এই দপ্তর এখনো আমাদের নজরে নেই।", en: "This office is not monitored yet." },
  ISSUER_UNKNOWN: {
    bn: "কোন দপ্তরের নোটিশ তা বোঝা যায়নি, অথবা দপ্তরটি নজরে নেই।",
    en: "The issuing office could not be identified, or it is not monitored.",
  },
  DATE_OUTSIDE_COVERAGE: {
    bn: "নোটিশের তারিখ আমাদের সংগ্রহের সময়সীমার বাইরে।",
    en: "The notice's date is outside the period we have collected.",
  },
  NO_DATE_TO_CHECK_COVERAGE: { bn: "নোটিশে কোনো তারিখ পড়া যায়নি।", en: "No date could be read in the notice." },
  V1_NO_UNIQUE_MATCH: {
    bn: "একাধিক দাপ্তরিক নোটিশের সাথে সমানভাবে মেলে।",
    en: "It fits more than one official notice equally well.",
  },
  LOGGED_NOTICE_FAILS_INVARIANTS: {
    bn: "লগের নোটিশটি আমাদের নিজস্ব যাচাই পার হয়নি।",
    en: "The logged notice failed our own checks.",
  },
  OCR_WORDS_UNALIGNED: { bn: "ছবির লেখা ঠিকভাবে পড়া যায়নি।", en: "The text in the image could not be read reliably." },
};

export const FLAGS: Record<string, { bn: string; en: string }> = {
  BANGLA_AND_ENGLISH_DATES_DISAGREE: {
    bn: "বাংলা ও ইংরেজি তারিখ মেলে না",
    en: "The Bangla and English dates disagree",
  },
  WEEKDAY_DOES_NOT_MATCH_DATE: { bn: "বার ও তারিখ মেলে না", en: "The weekday doesn't match the date" },
};
