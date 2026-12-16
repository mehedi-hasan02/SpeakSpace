export type EnglishLevel = "beginner" | "intermediate" | "advanced";
export type CommunityType = "company" | "club" | "university" | "startup" | "other";
export type ConversationStyle = "formal" | "casual" | "professional";
export type SessionStatus = "created" | "active" | "ended" | "failed";
export type ReportStatus = "pending" | "completed" | "failed";
export type Trend = "up" | "down" | "steady";
export type SkillName = "grammar" | "vocabulary" | "coherence" | "fluency" | "pronunciation";

export type User = {
  id: string;
  email: string;
  full_name: string;
  english_level: EnglishLevel;
};

export type Member = {
  id: string;
  community_id: string;
  name: string;
  role: string;
  personality: string;
  speaking_style: string;
  voice: string;
  english_level: EnglishLevel;
  instructions: string | null;
};

export type Community = {
  id: string;
  name: string;
  description: string | null;
  community_type: CommunityType;
  topics: string[];
  english_level: EnglishLevel;
  conversation_style: ConversationStyle;
  session_minutes: number;
  members: Member[];
};

export type MemberTemplate = Pick<
  Member,
  "name" | "role" | "personality" | "speaking_style" | "voice"
>;

export type CommunityTemplate = Omit<Community, "id" | "members"> & {
  key: string;
  members: MemberTemplate[];
};

export type PracticeSession = {
  id: string;
  community_id: string;
  status: SessionStatus;
  planned_minutes: number;
  started_at: string | null;
  ended_at: string | null;
  created_at: string;
};

export type SessionAllowance = {
  limit: number | null;
  used: number;
  remaining: number | null;
  available_at: string | null;
};

export type Message = {
  id: string;
  speaker: "user" | "member";
  member_id: string | null;
  speaker_name: string;
  text: string;
  start_ms: number;
  end_ms: number;
  interrupted: boolean;
};

export type SessionDetail = PracticeSession & {
  messages: Message[];
};

export type JoinToken = {
  token: string;
  url: string;
  room_name: string;
  identity: string;
  expires_in: number;
};

export type Scores = {
  overall: number | null;
  grammar: number | null;
  vocabulary: number | null;
  coherence: number | null;
  fluency: number | null;
  pronunciation: number | null;
};

export type Example = {
  quote: string;
  issue: string;
  suggestion: string;
};

export type SkillFeedback = {
  score: number | null;
  summary: string;
  examples: Example[];
};

export type FluencyMetrics = {
  learner_turns: number;
  learner_words: number;
  speaking_seconds: number;
  words_per_minute: number | null;
  mean_words_per_turn: number | null;
  short_turn_share: number | null;
  median_reply_delay_seconds: number | null;
  learner_talk_share: number | null;
  filler_count: number;
  fillers_per_100_words: number | null;
  lexical_diversity: number | null;
  non_english_words: number;
  english_share: number | null;
};

export type Report = {
  id: string;
  session_id: string;
  status: ReportStatus;
  scores: Scores;
  skills: Partial<Record<SkillName, SkillFeedback>>;
  summary: string;
  strengths: string[];
  next_steps: string[];
  metrics: FluencyMetrics | null;
  retries_left: number;
  created_at: string;
  completed_at: string | null;
};

export type ReportSummary = {
  id: string;
  session_id: string;
  community_id: string;
  community_name: string;
  session_started_at: string;
  status: ReportStatus;
  scores: Scores;
  completed_at: string | null;
};

export type ScorePoint = {
  session_id: string;
  session_started_at: string;
  score: number;
};

export type SkillProgress = {
  latest: number | null;
  average: number | null;
  trend: Trend | null;
  points: ScorePoint[];
};

export type Progress = {
  sessions_evaluated: number;
  speaking_minutes: number;
  skills: Record<keyof Scores, SkillProgress>;
};
