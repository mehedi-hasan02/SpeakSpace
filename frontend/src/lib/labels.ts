import type { CommunityType, ConversationStyle, EnglishLevel } from "@/lib/api/types";

export const COMMUNITY_TYPE_LABELS: Record<CommunityType, string> = {
  company: "Company",
  club: "Club",
  university: "University",
  startup: "Startup",
  other: "Other",
};

export const ENGLISH_LEVEL_LABELS: Record<EnglishLevel, string> = {
  beginner: "Beginner",
  intermediate: "Intermediate",
  advanced: "Advanced",
};

export const CONVERSATION_STYLE_LABELS: Record<ConversationStyle, string> = {
  formal: "Formal",
  casual: "Casual",
  professional: "Professional",
};
