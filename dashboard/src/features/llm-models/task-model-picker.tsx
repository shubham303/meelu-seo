"use client";

import { useEffect, useState } from "react";
import {
  TIER_LABEL,
  defaultModel,
  listModels,
  listOwnModels,
  OWN_KEY_LABEL,
  ownModelId,
  price,
  setDefaultModel,
  setTaskModel,
  useTaskModel,
  type LlmModel,
  type LlmTier,
  type OwnModels,
} from "./models";

const TIERS: LlmTier[] = ["featured", "well_known", "other"];

export function TaskModelPicker() {
  const chosen = useTaskModel();
  const [models, setModels] = useState<LlmModel[] | null>(null);
  const [own, setOwn] = useState<OwnModels[]>([]);
  const [fallback, setFallback] = useState("");

  useEffect(() => {
    let live = true;
    void Promise.all([
      listModels(),
      defaultModel(),
      listOwnModels().catch(() => [] as OwnModels[]),
    ])
      .then(([list, chosenDefault, ownList]) => {
        if (!live) return;
        setModels(list);
        setOwn(ownList);
        const first = ownList[0];
        setFallback(first ? ownModelId(first.provider, first.defaultModel) : chosenDefault);
      })
      .catch(() => {});
    return () => {
      live = false;
    };
  }, []);

  useEffect(() => {
    if (!chosen || !models) return;
    const listed =
      models.some((m) => m.id === chosen) ||
      own.some((o) => o.models.some((m) => ownModelId(o.provider, m.id) === chosen));
    if (!listed) setTaskModel(null);
  }, [chosen, models, own]);

  if (!models) return null;
  const value = chosen ?? fallback;
  const listed =
    models.some((m) => m.id === value) ||
    own.some((o) => o.models.some((m) => ownModelId(o.provider, m.id) === value));
  const choose = (id: string) => {
    setTaskModel(id);
    setFallback(id);
    void setDefaultModel(id).catch(() => {});
  };
  const nameOf = (id: string) =>
    models.find((m) => m.id === id)?.name ??
    own.flatMap((o) => o.models.map((m) => ({ ...m, id: ownModelId(o.provider, m.id) })))
      .find((m) => m.id === id)?.name ??
    id;

  return (
    <select
      value={value}
      onChange={(e) => choose(e.target.value)}
      aria-label="Model for new tasks"
      title="The model you pick stays your default for new tasks. A task keeps the model it started with."
      className="max-w-[11rem] shrink-0 cursor-pointer truncate rounded-full border border-edge2 bg-transparent px-2.5 py-1.5 text-xs text-sub transition-colors hover:border-accent focus:border-accent focus:outline-none"
    >
      {!listed && value && <option value={value}>{nameOf(value)}</option>}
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
                {m.name} · {price(m.inputUsdPerMillion)} in / {price(m.outputUsdPerMillion)} out
              </option>
            ))}
          </optgroup>
        );
      })}
    </select>
  );
}
