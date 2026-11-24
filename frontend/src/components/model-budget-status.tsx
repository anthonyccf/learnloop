import type { ModelBudget } from "@/lib/backend";

const dollars = new Intl.NumberFormat("en-US", {
  style: "currency", currency: "USD", maximumFractionDigits: 4,
});

export function ModelBudgetStatus({ budget, label }: { budget: ModelBudget; label: string }) {
  return <p className={budget.status === "available" ? "expert-usage-note" : "expert-alert"} role="status">
    {label}: {dollars.format(budget.spentUsd)} spent of {dollars.format(budget.limitUsd)} USD ({dollars.format(budget.remainingUsd)} remaining).
    {budget.status === "warning" && " At least 80% used."}
    {budget.status === "reached" && " Cap reached. Raise the cap in backend settings to continue."}
  </p>;
}
