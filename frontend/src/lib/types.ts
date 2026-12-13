export type User = {
  id: string;
  email: string;
  full_name: string;
  english_level: string;
};

export type Member = {
  id: string;
  name: string;
  role: string;
};

export type Community = {
  id: string;
  name: string;
  description: string | null;
  session_minutes: number;
  members: Member[];
};

export type SessionStatus = "created" | "active" | "ended" | "failed";

export type PracticeSession = {
  id: string;
  community_id: string;
  status: SessionStatus;
  planned_minutes: number;
  started_at: string | null;
  ended_at: string | null;
  created_at: string;
};

export type ReportStatus = "pending" | "completed" | "failed";

export type Scores = {
  overall: number | null;
  grammar: number | null;
  vocabulary: number | null;
  coherence: number | null;
  fluency: number | null;
};

export type ReportSummary = {
  id: string;
  session_id: string;
  status: ReportStatus;
  scores: Scores;
};

export type Report = ReportSummary & {
  summary: string;
};
