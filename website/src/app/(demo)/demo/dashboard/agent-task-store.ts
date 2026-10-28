import { forgetDraftText } from "@demo/lib/draft-text";

const PREFIX = "meelu-agent-tasks";
const MAX_TASKS = 30;
const MAX_AGE_MS = 7 * 24 * 60 * 60 * 1000;
const MAX_ITEMS = 300;

export interface StoredChat<Item> {
  items: Item[];
  sessionId: string | null;
  done: boolean;
}

function listKey(userId: string): string {
  return `${PREFIX}:${userId}`;
}

function chatKey(userId: string, taskId: string): string {
  return `${PREFIX}:${userId}:${taskId}`;
}

function read<T>(key: string): T | null {
  try {
    const raw = window.localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : null;
  } catch {
    return null;
  }
}

function write(key: string, value: unknown): void {
  try {
    window.localStorage.setItem(key, JSON.stringify(value));
  } catch {
    return;
  }
}

function remove(key: string): void {
  try {
    window.localStorage.removeItem(key);
  } catch {
    return;
  }
}

export function loadTasks<Task extends { id: string; createdAt: number }>(userId: string): Task[] {
  const stored = read<Task[]>(listKey(userId));
  if (!Array.isArray(stored)) return [];
  const cutoff = Date.now() - MAX_AGE_MS;
  const kept = stored
    .filter((t) => typeof t?.id === "string" && t.createdAt >= cutoff)
    .sort((a, b) => b.createdAt - a.createdAt)
    .slice(0, MAX_TASKS);
  const keptIds = new Set(kept.map((t) => t.id));
  for (const t of stored) if (!keptIds.has(t?.id)) dropChat(userId, t?.id);
  return kept.reverse();
}

export function saveTasks<Task extends { createdAt: number }>(userId: string, tasks: Task[]): void {
  write(listKey(userId), tasks.slice(-MAX_TASKS));
}

export function loadChat<Item>(userId: string, taskId: string): StoredChat<Item> | null {
  const stored = read<StoredChat<Item>>(chatKey(userId, taskId));
  if (!stored || !Array.isArray(stored.items)) return null;
  return stored;
}

export function saveChat<Item>(userId: string, taskId: string, chat: StoredChat<Item>): void {
  write(chatKey(userId, taskId), { ...chat, items: chat.items.slice(-MAX_ITEMS) });
}

export function taskDraftKey(taskId: string): string {
  return `task:${taskId}`;
}

export function dropChat(userId: string, taskId: string): void {
  remove(chatKey(userId, taskId));
  forgetDraftText(taskDraftKey(taskId));
}
