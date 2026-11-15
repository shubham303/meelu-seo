"use client";

import { api, ApiError, useApi } from "@/lib/use-api";
import type { PlanKey } from "./plan";

export type BillingPeriod = "monthly" | "yearly";

export interface PlanOffer {
  key: PlanKey;
  name: string;
  rank: number;
  monthlyCents: number;
  yearlyCents: number;
  maxSites: number;
  pagesPerSite: number;
  monthlyCredits: number;
  rolloverCredits: number;
  desks: string[];
}

export interface CurrentPlan {
  plan: PlanKey;
  period: BillingPeriod | null;
  status: string;
  currentPeriodEnd: string | null;
  cancelAtPeriodEnd: boolean;
  scheduledPlan: PlanKey | null;
  scheduledPeriod: BillingPeriod | null;
  renewalCents: number | null;
}

export interface Credits {
  balance: number;
  planCredits: number;
  extraCredits: number;
  monthlyGrant: number;
  grantedThisMonth: number;
  usedThisMonth: number;
  rolloverMonths: number;
  rolloverCap: number;
  nextGrantAt: string;
  empty: boolean;
}

export interface CreditPack {
  available: boolean;
  credits: number;
  cents: number;
}

export type CreditGrantKind = "monthly" | "upgrade" | "pack" | "admin";

export interface CreditGrant {
  id: string;
  kind: CreditGrantKind;
  credits: number;
  cappedCredits: number;
  plan: PlanKey | null;
  note: string | null;
  createdAt: string;
}

export interface Plan {
  plans: PlanOffer[];
  current: CurrentPlan;
  credits: Credits;
  creditPack: CreditPack;
  desks: string[];
  checkoutAvailable: boolean;
  portalAvailable: boolean;
  siteCount: number;
  maxSites: number;
  contactEmail: string;
}

export interface ChangePreview {
  plan: PlanKey;
  period: BillingPeriod;
  timing: "now" | "renewal";
  chargeTodayCents: number;
  renewalCents: number;
  effectiveAt: string | null;
}

export const PLAN_PATH = "/api/v1/plan";

export const CREDIT_GRANTS_PATH = `${PLAN_PATH}/credits/grants?page=1&pageSize=6`;

export function usePlanDetails() {
  return useApi<Plan>(PLAN_PATH);
}

export function useCreditGrants() {
  return useApi<CreditGrant[]>(CREDIT_GRANTS_PATH);
}

export function offerOf(plan: Plan | null, key: string | null | undefined): PlanOffer | undefined {
  return plan?.plans.find((p) => p.key === key);
}

export function onTopPlan(plan: Plan): boolean {
  const rank = offerOf(plan, plan.current.plan)?.rank ?? 0;
  return plan.plans.every((p) => p.rank <= rank);
}

export function priceOf(offer: PlanOffer, period: BillingPeriod): number {
  return period === "monthly" ? offer.monthlyCents : offer.yearlyCents;
}

export function dollars(cents: number): string {
  const whole = cents % 100 === 0;
  return (cents / 100).toLocaleString("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: whole ? 0 : 2,
    maximumFractionDigits: 2,
  });
}

export function longDay(iso: string | null | undefined): string {
  if (!iso) return "your next renewal";
  return new Date(iso).toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric" });
}

export function startCheckout(plan: PlanKey, period: BillingPeriod): Promise<{ checkoutUrl: string }> {
  return api<{ checkoutUrl: string }>(`${PLAN_PATH}/checkout`, { method: "POST", body: { plan, period } });
}

export function buyCredits(quantity: number): Promise<{ checkoutUrl: string }> {
  return api<{ checkoutUrl: string }>(`${PLAN_PATH}/credits/checkout`, { method: "POST", body: { quantity } });
}

export function previewChange(plan: PlanKey, period: BillingPeriod): Promise<ChangePreview> {
  return api<ChangePreview>(`${PLAN_PATH}/change/preview`, { method: "POST", body: { plan, period } });
}

export function changePlan(plan: PlanKey, period: BillingPeriod): Promise<Plan> {
  return api<Plan>(`${PLAN_PATH}/change`, { method: "POST", body: { plan, period } });
}

export function dropScheduledChange(): Promise<Plan> {
  return api<Plan>(`${PLAN_PATH}/change/cancel`, { method: "POST" });
}

export function cancelPlan(): Promise<Plan> {
  return api<Plan>(`${PLAN_PATH}/cancel`, { method: "POST" });
}

export function resumePlan(): Promise<Plan> {
  return api<Plan>(`${PLAN_PATH}/resume`, { method: "POST" });
}

export function openPortal(): Promise<{ url: string }> {
  return api<{ url: string }>(`${PLAN_PATH}/portal`, { method: "POST" });
}

export function limitMessage(error: unknown, code: "site_limit"): string | null {
  return error instanceof ApiError && error.code === code ? error.message : null;
}

export function isNoCredits(error: unknown): boolean {
  return error instanceof ApiError && error.code === "no_credits";
}
