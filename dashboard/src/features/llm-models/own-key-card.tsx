"use client";

import { useEffect, useState } from "react";
import { Check, ExternalLink, KeyRound, Trash2 } from "lucide-react";
import { Button, Card, Field, Input, Select } from "@/components/ui";
import type { OwnKeyProvider, OwnKeysView } from "@/app/dashboard/agent-tasks";
import { OWN_KEY_LABEL, OWN_KEY_PROVIDERS, getOwnKeys, removeOwnKey, saveOwnKey } from "./models";

const PLACEHOLDER: Record<OwnKeyProvider, string> = {
  anthropic: "sk-ant-…",
  openrouter: "sk-or-…",
};

export function OwnKeyCard() {
  const [view, setView] = useState<OwnKeysView | null>(null);
  const [provider, setProvider] = useState<OwnKeyProvider>("anthropic");
  const [apiKey, setApiKey] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    void getOwnKeys()
      .then(setView)
      .catch((e: unknown) => setErr(e instanceof Error ? e.message : "Could not load your keys."));
  }, []);

  const run = async (work: () => Promise<OwnKeysView>) => {
    setBusy(true);
    setErr(null);
    setSaved(false);
    try {
      setView(await work());
      setApiKey("");
      setSaved(true);
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Could not save the key.");
    } finally {
      setBusy(false);
    }
  };

  const savedKeys = view ? OWN_KEY_PROVIDERS.filter((p) => view[p]?.saved) : [];
  const current = view?.[provider];

  return (
    <Card className="mb-6">
      <div className="flex items-center gap-2.5">
        <KeyRound size={15} className="text-accent shrink-0" />
        <p className="font-medium text-ink">Your own model key</p>
      </div>
      <p className="text-sm text-sub mt-1">
        Bring your own Anthropic or OpenRouter key and tasks that use it are billed to that account,
        not your Meelu credits. Its models then appear in the model picker in the chat. Meelu stores
        the key encrypted and uses it only for your tasks.
      </p>

      <div className="mt-4 grid gap-3 sm:grid-cols-[12rem_1fr]">
        <Field label="LLM provider">
          <Select
            value={provider}
            onChange={(e) => {
              setProvider(e.target.value as OwnKeyProvider);
              setApiKey("");
              setSaved(false);
              setErr(null);
            }}
            disabled={busy}
          >
            {OWN_KEY_PROVIDERS.map((p) => (
              <option key={p} value={p}>
                {OWN_KEY_LABEL[p]}
              </option>
            ))}
          </Select>
        </Field>
        <Field label="API key">
          <Input
            type="password"
            value={apiKey}
            onChange={(e) => setApiKey(e.target.value)}
            placeholder={
              current?.saved
                ? `${current.preview ?? "••••"} saved, type to replace`
                : PLACEHOLDER[provider]
            }
          />
        </Field>
      </div>

      {provider === "anthropic" && (
        <p className="text-sm text-sub mt-2">
          On a Claude Max or Team plan? You can claim monthly API credits for your key.{" "}
          <a
            href="https://support.claude.com/en/articles/17154008-monthly-api-credits-for-max-and-team-plans"
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1 text-accent hover:underline"
          >
            Claim credits <ExternalLink size={11} />
          </a>
        </p>
      )}

      <div className="mt-3 flex items-center gap-2">
        <Button
          onClick={() => void run(() => saveOwnKey(provider, { apiKey }))}
          disabled={busy || !apiKey.trim()}
        >
          <KeyRound size={14} /> {busy ? "Checking…" : "Save key"}
        </Button>
        {saved && (
          <span className="flex items-center gap-1.5 text-sm text-good">
            <Check size={14} /> Saved, applies to the next task
          </span>
        )}
      </div>
      {err && <p className="text-sm text-bad mt-2">{err}</p>}

      {savedKeys.length > 0 && (
        <ul className="mt-4 flex flex-col divide-y divide-edge border-t border-edge">
          {savedKeys.map((p) => (
            <li key={p} className="flex items-center justify-between gap-3 py-2.5 text-sm">
              <span className="text-ink">
                {OWN_KEY_LABEL[p]} <span className="text-faint">{view?.[p]?.preview ?? "••••"}</span>
              </span>
              <Button variant="ghost" onClick={() => void run(() => removeOwnKey(p))} disabled={busy}>
                <Trash2 size={14} /> Remove
              </Button>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}
