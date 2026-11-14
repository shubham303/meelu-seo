"use client";

import { useEffect, useState } from "react";
import { Check } from "lucide-react";
import { Card, Field, Select, Spinner } from "@/components/ui";
import type { OwnKeysView } from "@/app/dashboard/agent-tasks";
import { OwnKeyCard } from "@/features/llm-models/own-key-card";
import {
  OWN_KEY_LABEL,
  OWN_KEY_PROVIDERS,
  TIER_LABEL,
  defaultModel,
  getOwnKeys,
  listModels,
  listOwnModels,
  ownModelId,
  price,
  setDefaultModel,
  setTaskModel,
  type LlmModel,
  type LlmTier,
  type OwnModels,
} from "@/features/llm-models/models";
import { cn } from "@/lib/utils";

const TIERS: LlmTier[] = ["featured", "well_known", "other"];

function ModelPicker() {
  const [models, setModels] = useState<LlmModel[] | null>(null);
  const [own, setOwn] = useState<OwnModels[]>([]);
  const [value, setValue] = useState("");
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let live = true;
    void Promise.all([listModels(), defaultModel(), listOwnModels().catch(() => [] as OwnModels[])])
      .then(([list, chosen, ownList]) => {
        if (!live) return;
        setModels(list);
        setOwn(ownList);
        setValue(chosen);
      })
      .catch((e: unknown) => setError(e instanceof Error ? e.message : "Could not load the models."));
    return () => {
      live = false;
    };
  }, []);

  if (error) return <p className="text-sm text-bad">{error}</p>;
  if (!models) return <Spinner className="py-6" />;

  const choose = async (id: string) => {
    setValue(id);
    setSaved(false);
    try {
      await setDefaultModel(id);
      setTaskModel(id);
      setSaved(true);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not save the model.");
    }
  };

  return (
    <Field label="Model" hint="Used by your background agents and as the default in chat.">
      <div className="flex flex-wrap items-center gap-3">
        <div className="min-w-0 flex-[1_1_320px]">
          <Select value={value} onChange={(e) => void choose(e.target.value)}>
            {own.map((o) => (
              <optgroup key={o.provider} label={`Your ${OWN_KEY_LABEL[o.provider]} key`}>
                {o.models.map((m) => (
                  <option key={m.id} value={ownModelId(o.provider, m.id)}>
                    {m.name} · your key
                  </option>
                ))}
              </optgroup>
            ))}
            {TIERS.map((tier) => {
              const group = models.filter((m) => m.tier === tier);
              if (!group.length) return null;
              return (
                <optgroup key={tier} label={TIER_LABEL[tier]}>
                  {group.map((m) => (
                    <option key={m.id} value={m.id}>
                      {m.name} · {price(m.inputUsdPerMillion)} in / {price(m.outputUsdPerMillion)} out per million
                    </option>
                  ))}
                </optgroup>
              );
            })}
          </Select>
        </div>
        {saved && (
          <span className="flex items-center gap-1.5 text-sm text-good">
            <Check size={14} /> Saved
          </span>
        )}
      </div>
    </Field>
  );
}

export function AiTab() {
  const [keys, setKeys] = useState<OwnKeysView | null>(null);

  useEffect(() => {
    void getOwnKeys()
      .then(setKeys)
      .catch(() => undefined);
  }, []);

  const savedKey = keys ? OWN_KEY_PROVIDERS.find((p) => keys[p]?.saved) : undefined;

  return (
    <div className="flex flex-col gap-4">
      <Card className="flex flex-col gap-4 p-6">
        <h2 className="font-display text-lg font-bold text-ink">The AI that runs your agents</h2>
        <div className="flex flex-col gap-2.5">
          <div
            className={cn(
              "rounded-xl p-3.5",
              savedKey ? "border-2 border-accent bg-accent-soft" : "border border-edge",
            )}
          >
            <div className="font-bold text-ink">Your own key</div>
            <div className={cn("text-[13px]", savedKey ? "text-accent-hi" : "text-sub")}>
              {savedKey
                ? `${OWN_KEY_LABEL[savedKey]} ${keys?.[savedKey]?.preview ?? ""} · used when you pick one of its models. Not charged by Meelu.`
                : "Add an Anthropic or OpenRouter key below. Its use is billed to your account there, not to Meelu."}
            </div>
          </div>
          <div
            className={cn(
              "rounded-xl p-3.5",
              savedKey ? "border border-edge" : "border-2 border-accent bg-accent-soft",
            )}
          >
            <div className="font-bold text-ink">Meelu&apos;s AI</div>
            <div className={cn("text-[13px]", savedKey ? "text-sub" : "text-accent-hi")}>
              Used for any model not on your own key. Charged to your credits at cost.
            </div>
          </div>
        </div>
        <ModelPicker key={savedKey ?? "none"} />
      </Card>
      <OwnKeyCard />
    </div>
  );
}
