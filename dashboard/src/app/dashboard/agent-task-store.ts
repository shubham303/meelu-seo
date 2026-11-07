import { forgetDraftText } from "@/lib/draft-text";
import { api, apiPaged } from "@/lib/use-api";

const TASKS = "/api/v1/agent/tasks";
const MAX_TASKS = 30;
const MAX_ITEMS = 300;

export type StoredTaskStatus = "idle" | "running" | "done" | "failed";

export interface StoredChat<Item> {
  items: Item[];
  sessionId: string | null;
  done: boolean;
}

export interface StoredTaskFields {
  id: string;
  key?: string;
  title: string;
  endpoint: string;
  emptyHint: string;
  draft: Record<string, string | undefined>;
  params?: Record<string, string>;
  suggestions?: unknown[];
  global?: boolean;
  autoStart?: string;
  promptSurface?: string;
  siteId: string | null;
}

interface ServerTask<Item> {
  id: string;
  key: string | null;
  title: string;
  endpoint: string;
  emptyHint: string;
  draft: Record<string, string | undefined> | null;
  params: Record<string, string> | null;
  suggestions: unknown[] | null;
  global: boolean;
  autoStart: string | null;
  promptSurface: string | null;
  siteId: string | null;
  status: StoredTaskStatus;
  done: boolean;
  sessionId: string | null;
  items?: Item[] | null;
  createdAt: string;
}

export interface StoredTask extends StoredTaskFields {
  createdAt: number;
  status: StoredTaskStatus;
}

function fromServer(t: ServerTask<unknown>): StoredTask {
  return {
    id: t.id,
    key: t.key ?? undefined,
    title: t.title,
    endpoint: t.endpoint,
    emptyHint: t.emptyHint,
    draft: t.draft ?? {},
    params: t.params ?? undefined,
    suggestions: t.suggestions ?? undefined,
    global: t.global,
    autoStart: t.autoStart ?? undefined,
    promptSurface: t.promptSurface ?? undefined,
    siteId: t.siteId,
    status: t.status,
    createdAt: new Date(t.createdAt).getTime(),
  };
}

export async function loadTasks(): Promise<StoredTask[]> {
  const page = await apiPaged<ServerTask<unknown>>(`${TASKS}?page_size=${MAX_TASKS}`);
  return page.data.map(fromServer).sort((a, b) => a.createdAt - b.createdAt);
}

export async function createTask(task: StoredTaskFields): Promise<void> {
  await api(TASKS, {
    method: "POST",
    body: {
      id: task.id,
      key: task.key ?? null,
      title: task.title,
      endpoint: task.endpoint,
      emptyHint: task.emptyHint,
      draft: task.draft,
      params: task.params ?? null,
      suggestions: task.suggestions ?? null,
      global: task.global ?? false,
      autoStart: task.autoStart ?? null,
      promptSurface: task.promptSurface ?? null,
      siteId: task.siteId,
    },
  });
}

const pendingCreates = new Map<string, Promise<void>>();

export function rememberCreate(id: string, created: Promise<void>): void {
  pendingCreates.set(id, created);
  void created.finally(() => {
    if (pendingCreates.get(id) === created) pendingCreates.delete(id);
  });
}

async function afterCreate(id: string): Promise<void> {
  await pendingCreates.get(id)?.catch(() => {});
}

export async function updateTaskStatus(id: string, status: StoredTaskStatus): Promise<void> {
  await afterCreate(id);
  await api(`${TASKS}/${encodeURIComponent(id)}`, { method: "PATCH", body: { status } });
}

export async function loadChat<Item>(taskId: string): Promise<StoredChat<Item> | null> {
  await afterCreate(taskId);
  const task = await api<ServerTask<Item>>(`${TASKS}/${encodeURIComponent(taskId)}`);
  if (!Array.isArray(task.items)) return null;
  return { items: task.items, sessionId: task.sessionId, done: task.done };
}

export async function saveChat<Item>(taskId: string, chat: StoredChat<Item>): Promise<void> {
  await afterCreate(taskId);
  await api(`${TASKS}/${encodeURIComponent(taskId)}`, {
    method: "PATCH",
    body: { items: chat.items.slice(-MAX_ITEMS), sessionId: chat.sessionId, done: chat.done },
  });
}

export function taskDraftKey(taskId: string): string {
  return `task:${taskId}`;
}

export async function dropTask(taskId: string): Promise<void> {
  forgetDraftText(taskDraftKey(taskId));
  await afterCreate(taskId);
  await api(`${TASKS}/${encodeURIComponent(taskId)}`, { method: "DELETE" });
}
