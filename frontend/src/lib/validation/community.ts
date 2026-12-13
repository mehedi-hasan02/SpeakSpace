import { z } from "zod";

export const MIN_SESSION_MINUTES = 5;
export const MAX_SESSION_MINUTES = 30;
export const MAX_TOPICS = 10;
export const MIN_MEMBERS = 2;
export const MAX_MEMBERS = 3;

export const COMMUNITY_TYPES = ["company", "club", "university", "startup", "other"] as const;
export const ENGLISH_LEVELS = ["beginner", "intermediate", "advanced"] as const;
export const CONVERSATION_STYLES = ["formal", "casual", "professional"] as const;

export const communitySchema = z.object({
  name: z.string().min(1, "Enter a name.").max(100, "Use at most 100 characters."),
  description: z.string().max(2000, "Use at most 2000 characters."),
  community_type: z.enum(COMMUNITY_TYPES, "Choose a type."),
  topics: z.array(z.string().max(100)).max(MAX_TOPICS, `Use at most ${MAX_TOPICS} topics.`),
  english_level: z.enum(ENGLISH_LEVELS, "Choose a level."),
  conversation_style: z.enum(CONVERSATION_STYLES, "Choose a style."),
  session_minutes: z.coerce
    .number<string>()
    .int("Use whole minutes.")
    .min(MIN_SESSION_MINUTES, `Use at least ${MIN_SESSION_MINUTES} minutes.`)
    .max(MAX_SESSION_MINUTES, `Use at most ${MAX_SESSION_MINUTES} minutes.`),
});

export const memberSchema = z.object({
  name: z.string().min(1, "Enter a name.").max(50, "Use at most 50 characters."),
  role: z.string().min(1, "Enter a role.").max(100, "Use at most 100 characters."),
  personality: z
    .string()
    .min(1, "Describe the personality.")
    .max(1000, "Use at most 1000 characters."),
  speaking_style: z
    .string()
    .min(1, "Describe how they speak.")
    .max(300, "Use at most 300 characters."),
  voice: z.string().min(1, "Choose a voice."),
});

export type CommunityInput = z.infer<typeof communitySchema>;
export type MemberInput = z.infer<typeof memberSchema>;
