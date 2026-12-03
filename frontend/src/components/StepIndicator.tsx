"use client";

import { Check, Download, Sliders, Upload } from "lucide-react";
import type { StepKey } from "@/types/pasfoto";

interface StepIndicatorProps {
  currentStep: StepKey;
  canNavigateToStep: (step: StepKey) => boolean;
  onSelectStep: (step: StepKey) => void;
}

const STEPS: { key: StepKey; label: string; icon: typeof Upload }[] = [
  { key: 1, label: "1. Upload", icon: Upload },
  { key: 2, label: "2. Atur", icon: Sliders },
  { key: 3, label: "3. Download", icon: Download },
];

export function StepIndicator({
  currentStep,
  canNavigateToStep,
  onSelectStep,
}: StepIndicatorProps) {
  return (
    <nav aria-label="Tahapan pembuatan pas foto" className="mx-auto max-w-2xl">
      <ol className="grid grid-cols-3 gap-2 sm:gap-4">
        {STEPS.map((step) => {
          const Icon = step.icon;
          const isActive = currentStep === step.key;
          const isDone = currentStep > step.key;
          const clickable = canNavigateToStep(step.key);

          return (
            <li key={step.key}>
              <button
                type="button"
                disabled={!clickable}
                onClick={() => clickable && onSelectStep(step.key)}
                className={`flex w-full items-center justify-center gap-2 rounded-xl border px-3 py-2.5 text-sm font-semibold transition ${
                  isActive
                    ? "border-rose-600 bg-rose-600 text-white shadow-sm"
                    : isDone
                    ? "border-emerald-500/40 bg-emerald-50 text-emerald-700 hover:bg-emerald-100 dark:bg-emerald-950/40 dark:text-emerald-300"
                    : "border-slate-200 bg-white text-slate-500 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-400"
                } ${!clickable ? "cursor-not-allowed opacity-60" : "cursor-pointer"}`}
              >
                {isDone ? (
                  <Check className="h-4 w-4 shrink-0" />
                ) : (
                  <Icon className="h-4 w-4 shrink-0" />
                )}
                <span className="truncate">{step.label}</span>
              </button>
            </li>
          );
        })}
      </ol>
    </nav>
  );
}
