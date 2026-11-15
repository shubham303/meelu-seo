
export interface Ingredients {
  words: number;
  sentences: number;
  syllables: number;
  letters: number;
  complexWords: number;
  polysyllables: number;
}

export function fleschReadingEase({ words, sentences, syllables }: Ingredients): number {
  if (words === 0 || sentences === 0) return 0;
  return 206.835 - 1.015 * (words / sentences) - 84.6 * (syllables / words);
}

export function fleschKincaidGrade({ words, sentences, syllables }: Ingredients): number {
  if (words === 0 || sentences === 0) return 0;
  return 0.39 * (words / sentences) + 11.8 * (syllables / words) - 15.59;
}

export function automatedReadabilityIndex({ words, sentences, letters }: Ingredients): number {
  if (words === 0 || sentences === 0) return 0;
  return 4.71 * (letters / words) + 0.5 * (words / sentences) - 21.43;
}

export function gunningFog({ words, sentences, complexWords }: Ingredients): number {
  if (words === 0 || sentences === 0) return 0;
  return 0.4 * (words / sentences + 100 * (complexWords / words));
}

export function smogIndex({ sentences, polysyllables }: Ingredients): number {
  if (sentences === 0) return 0;
  return 1.043 * Math.sqrt(polysyllables * (30 / sentences)) + 3.1291;
}

export function colemanLiau({ words, sentences, letters }: Ingredients): number {
  if (words === 0) return 0;
  const l = (letters / words) * 100;
  const s = (sentences / words) * 100;
  return 0.0588 * l - 0.296 * s - 15.8;
}

export type Tone = "good" | "warn" | "bad";

export interface FleschBand {
  min: number;
  label: string;
  school: string;
  tone: Tone;
  audience: string;
}

export const FLESCH_BANDS: FleschBand[] = [
  {
    min: 90,
    label: "Very easy",
    school: "5th grade",
    tone: "good",
    audience: "An average 11-year-old follows this without effort.",
  },
  {
    min: 80,
    label: "Easy",
    school: "6th grade",
    tone: "good",
    audience: "It reads like conversation, which is roughly where consumer email and ad copy sit.",
  },
  {
    min: 70,
    label: "Fairly easy",
    school: "7th grade",
    tone: "good",
    audience: "Almost everyone reads this comfortably, and popular fiction sits here.",
  },
  {
    min: 60,
    label: "Plain English",
    school: "8th to 9th grade",
    tone: "good",
    audience: "Most US adults read this comfortably, so it is the usual target for web writing.",
  },
  {
    min: 50,
    label: "Fairly difficult",
    school: "10th to 12th grade",
    tone: "warn",
    audience: "It is fine for a trade audience but heavy going for a general one.",
  },
  {
    min: 30,
    label: "Difficult",
    school: "College",
    tone: "warn",
    audience: "Readers will re-read sentences, which is acceptable for technical documentation.",
  },
  {
    min: 10,
    label: "Very difficult",
    school: "College graduate",
    tone: "bad",
    audience: "This is academic writing, and most readers give up rather than decode it.",
  },
  {
    min: Number.NEGATIVE_INFINITY,
    label: "Extremely difficult",
    school: "Professional",
    tone: "bad",
    audience: "This is legal and scientific writing, read mostly by people who are paid to read it.",
  },
];

export function fleschBand(score: number): FleschBand {
  return FLESCH_BANDS.find((band) => score >= band.min) ?? FLESCH_BANDS[FLESCH_BANDS.length - 1];
}

export function gradeAudience(grade: number): string {
  const years = Math.round(grade);
  if (years <= 4) return "At 4th grade or below, it is simple enough for anyone, including a child.";
  if (years === 5) return "At 5th grade, it is very easy, and plain-language public information sits here.";
  if (years === 6) return "At 6th grade, it is easy, and it is the level most newspapers aim for.";
  if (years === 7) return "At 7th grade, it is easy for a general audience.";
  if (years === 8) return "At 8th grade, most US adults read it comfortably.";
  if (years === 9) return "At 9th grade, it is still comfortable but slightly formal.";
  if (years === 10) return "At 10th grade, it is fine for a trade or B2B audience.";
  if (years === 11 || years === 12) return "At 11th to 12th grade, it is demanding for a general reader.";
  if (years <= 16) return "At college level, expect readers to skim rather than read.";
  return "At postgraduate level, almost nobody reads it voluntarily.";
}

export function gradeLabel(grade: number): string {
  const years = Math.max(1, Math.round(grade));
  if (years >= 17) return "Postgraduate";
  if (years >= 13) return `College, year ${years - 12}`;
  const suffix = years === 1 ? "st" : years === 2 ? "nd" : years === 3 ? "rd" : "th";
  return `${years}${suffix} grade`;
}

export function gradeTone(grade: number): Tone {
  if (grade <= 9) return "good";
  if (grade <= 12) return "warn";
  return "bad";
}
