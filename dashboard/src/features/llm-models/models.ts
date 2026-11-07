"use client";

import { useSyncExternalStore } from "react";
import { api } from "@/lib/use-api";
import type { OwnKeyProvider, OwnKeysView, OwnModel } from "@/app/dashboard/agent-tasks";

export type LlmTier = "featured" | "well_known" | "other";

export interface LlmModel {
  id: string;
  name: string;
  provider: string;
  tier: LlmTier;
  inputUsdPerMillion: number;
  outputUsdPerMillion: number;
  contextLength: number;
}

export const TIER_LABEL: Record<LlmTier, string> = {
  featured: "Recommended",
  well_known: "Well-known providers",
  other: "Other models",
};

const LIST_MS = 6 * 60 * 60 * 1000;
let listed: { at: number; models: Promise<LlmModel[]> } | null = null;

export function listModels(): Promise<LlmModel[]> {
  if (!listed || Date.now() - listed.at > LIST_MS) {
    const models = api<LlmModel[]>("/api/v1/llm/models");
    listed = { at: Date.now(), models };
    models.catch(() => {
      listed = null;
    });
  }
  return listed.models;
}

export async function defaultModel(): Promise<string> {
  return (await api<{ defaultModel: string }>("/api/v1/llm/preference")).defaultModel;
}

export async function setDefaultModel(id: string): Promise<string> {
  const res = await api<{ defaultModel: string }>("/api/v1/llm/preference", {
    method: "PUT",
    body: { defaultModel: id },
  });
  return res.defaultModel;
}

export const OWN_KEY_PROVIDERS: OwnKeyProvider[] = ["anthropic", "openrouter"];

export const OWN_KEY_LABEL: Record<OwnKeyProvider, string> = {
  anthropic: "Anthropic",
  openrouter: "OpenRouter",
};

export function ownModelId(provider: OwnKeyProvider, id: string): string {
  return `own:${provider}/${id}`;
}

export interface OwnModels {
  provider: OwnKeyProvider;
  models: OwnModel[];
  defaultModel: string;
}

export function getOwnKeys(): Promise<OwnKeysView> {
  return api<OwnKeysView>("/api/v1/llm/own-keys");
}

export function saveOwnKey(
  provider: OwnKeyProvider,
  payload: { apiKey?: string; defaultModel?: string },
): Promise<OwnKeysView> {
  return api<OwnKeysView>(`/api/v1/llm/own-keys/${provider}`, { method: "PUT", body: payload });
}

export function removeOwnKey(provider: OwnKeyProvider): Promise<OwnKeysView> {
  return api<OwnKeysView>(`/api/v1/llm/own-keys/${provider}`, { method: "DELETE" });
}

export function ownKeyModels(provider: OwnKeyProvider): Promise<OwnModel[]> {
  return api<OwnModel[]>(`/api/v1/llm/own-keys/${provider}/models`);
}

export async function listOwnModels(): Promise<OwnModels[]> {
  const keys = await getOwnKeys();
  const saved = OWN_KEY_PROVIDERS.filter((p) => keys[p]?.saved);
  const lists = await Promise.all(
    saved.map(async (provider) => {
      const models = await ownKeyModels(provider).catch(() => [] as OwnModel[]);
      return { provider, models, defaultModel: keys[provider].defaultModel };
    }),
  );
  return lists.filter((l) => l.models.length > 0);
}

export function price(usdPerMillion: number): string {
  if (usdPerMillion === 0) return "free";
  return `$${usdPerMillion < 1 ? usdPerMillion.toFixed(3).replace(/0$/, "") : usdPerMillion.toFixed(2)}`;
}

let taskModelId: string | null = null;
const listeners = new Set<() => void>();

export function taskModel(): string | null {
  return taskModelId;
}

export function setTaskModel(id: string | null): void {
  taskModelId = id;
  for (const listener of listeners) listener();
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function useTaskModel(): string | null {
  return useSyncExternalStore(subscribe, taskModel, () => null);
}
