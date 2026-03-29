// frontend/src/store/index.ts
import { create } from "zustand";
import type { TestResult } from "@/lib/api";

interface AppStore {
  activeRunId: string | null;
  runResults: TestResult[];
  setActiveRunId: (id: string | null) => void;
  addRunResult: (r: TestResult) => void;
  clearRunResults: () => void;
}

export const useAppStore = create<AppStore>((set) => ({
  activeRunId: null,
  runResults: [],
  setActiveRunId: (id) => set({ activeRunId: id }),
  addRunResult: (r) => set((s) => ({ runResults: [...s.runResults, r] })),
  clearRunResults: () => set({ runResults: [] }),
}));
