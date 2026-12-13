"use client";

import { useRouter } from "next/navigation";
import { useCallback } from "react";

import { ApiError, requestJson } from "@/lib/api";

export type Backend = <T>(path: string, method?: string, body?: unknown) => Promise<T>;

export function useBackend(): Backend {
  const router = useRouter();
  return useCallback(
    async <T,>(path: string, method?: string, body?: unknown): Promise<T> => {
      try {
        return await requestJson<T>(`/api/backend${path}`, method, body);
      } catch (error) {
        if (error instanceof ApiError && error.status === 401) {
          router.replace("/login");
        }
        throw error;
      }
    },
    [router],
  );
}
