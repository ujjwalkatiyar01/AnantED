/**
 * Wire types, mirroring docs/06-API-CONTRACT.md exactly.
 *
 * Two absences here are load-bearing, not oversights:
 *   1. No publish/approve/review shape exists. The pipeline publishes itself.
 *   2. No `persona` field on any student-facing type. The label is resolved
 *      server-side and never crosses the wire.
 */

/** Mirrors backend/app/core/languages.py — keep the two in step. */
export type Language =
  | 'en'
  | 'hi'
  | 'bn'
  | 'mr'
  | 'gu'
  | 'te'
  | 'ta'
  | 'pa'
  | 'ar'
  | 'zh'
  | 'ja'
  | 'ko'
  | 'es'
  | 'fr';
export type Detail = 'simple' | 'detailed';
export type Role = 'teacher' | 'student';

export type ProcessingStatus = 'UPLOADED' | 'PROCESSING' | 'READY' | 'PARTIAL' | 'FAILED';
export type StageState = 'waiting' | 'running' | 'done' | 'failed';
export type InputDoor = 'video' | 'transcript' | 'transcriptWithBoards';

export interface ApiErrorBody {
  error: { code: string; message: string; requestId: string };
}

export interface User {
  id: string;
  displayName: string;
  role: Role;
  preferredLanguage: Language;
  marks?: number | null;
  thinkingBand?: string | null;
  commBand?: string | null;
}

export interface LoginResponse {
  accessToken: string;
  refreshToken: string;
  expiresIn: number;
  user: User;
}

export interface Capabilities {
  hasBoard: boolean;
  hasVisuals: boolean;
  hasTimestamps: boolean;
}

export interface LectureListItem {
  id: string;
  title: string;
  processingStatus: ProcessingStatus;
  durationMs: number | null;
  targetLanguages: Language[];
  capabilities: Capabilities;
  momentsCount: number;
  publishedAt: string | null;
  /** Server-rendered plain-language state line. Never compose this client-side. */
  detail: string;
}

export interface LectureDetail {
  id: string;
  title: string;
  sourceLanguage: Language;
  processingStatus: ProcessingStatus;
  durationMs: number | null;
  momentsCount: number;
  capabilities: Capabilities;
  availableLanguages: { code: Language; notesReady: boolean; translationReady: boolean }[];
  quality: {
    formulasVerified: number;
    formulasWithheld: number;
    sensesLocked: number;
    boardsUnreadable: number;
  };
}

export interface StageInfo {
  key: string;
  label: string;
  state: StageState;
  elapsedMs?: number;
  done?: number;
  total?: number | null;
  error?: string;
}

export interface StatusResponse {
  lectureId: string;
  processingStatus: ProcessingStatus;
  currentStage: string | null;
  elapsedMs: number;
  /** Non-null while still PROCESSING is normal — that is the early publish. */
  publishedAt: string | null;
  stages: StageInfo[];
  parallelGroup: string[];
  warnings: { code: string; message: string }[];
  retryable: boolean;
}

export interface Moment {
  id: string;
  sequenceNo: number;
  startMs: number;
  endMs: number;
  topicLabel: string | null;
  keyTakeaway: string | null;
  originalTranscript: string;
  translatedTranscript: string | null;
  ocrText: string | null;
  formulaLatex: string | null;
  /** false → the item was withheld; render the source and say so. */
  formulaVerified: boolean;
  assetIds: string[];
}

export interface MomentsResponse {
  language: Language;
  translationAvailable: boolean;
  items: Moment[];
  nextCursor: string | null;
}

export interface GlossaryItem {
  term: string;
  chosenSense: string;
  keptInEnglish: boolean;
  rejected: string[];
  evidence: string;
  evidenceMomentId: string | null;
  evidenceAssetId: string | null;
  confidence: number;
  /** false → deliberately left in the source language. Say so, don't hide it. */
  resolved: boolean;
}

export interface NotesResponse {
  lectureId: string;
  language: Language;
  detail: Detail;
  sections: {
    overview: string;
    topicWiseKeyPoints: { topic: string; points: string[]; sourceMomentIds: string[] }[];
    glossary: {
      term: string;
      meaning: string;
      keptInEnglish: boolean;
      evidence: string;
    }[];
    recap: string;
  };
  updatedAt: string | null;
}

export interface Citation {
  momentId: string;
  startMs?: number;
  endMs?: number;
  transcriptSnippet?: string;
  assetId?: string | null;
  formulaLatex?: string;
  formulaVerified?: boolean;
}

export interface AskResponse {
  questionId: string;
  grounded: boolean;
  intent: string;
  answer: string;
  citations: Citation[];
  modelPath: string;
  refusalReason?: string | null;
  /** Present on a refusal so the UI can redirect the student usefully. */
  lectureCovers?: string[];
}

export interface VisualExplanation {
  assetId: string;
  visualType: string;
  description: string;
  explanation: string;
  linkedMomentIds: string[];
  qualityStatus: 'ok' | 'degraded';
}

export interface ClassStudent {
  id: string;
  displayName: string;
  preferredLanguage: Language;
  marks: number | null;
  thinkingBand: string | null;
  commBand: string | null;
  /** Teacher-only surface. This never appears in a student response. */
  persona: string | null;
  parentName: string | null;
  assessedAt: string | null;
}

export interface StudentProfile {
  id: string;
  displayName: string;
  preferredLanguage: Language;
  marks: number | null;
  thinkingBand: string | null;
  commBand: string | null;
  assessedAt: string | null;
}

export interface SignedAsset {
  url: string;
  expiresAt: string;
  contentType: string;
}

export interface AnonymousQuestion {
  id: string;
  language: Language;
  intent: string;
  questionText: string;
  grounded: boolean;
  refusalReason: string | null;
  createdAt: string | null;
}
