import { create } from "zustand";

export interface RecordedStep {
  action: string;
  selector: string;
  value: string;
  index?: number;
}

interface RecordingState {
  isRecording: boolean;
  steps: RecordedStep[];
  targetUrl: string;
  yamlContent: string | null;
  setRecording: (url: string) => void;
  addStep: (step: RecordedStep) => void;
  appendSteps: (newSteps: RecordedStep[]) => void;
  setSteps: (steps: RecordedStep[]) => void;
  setYaml: (yaml: string | null) => void;
  stopRecording: () => void;
  clearSteps: () => void;
}

export const useRecordingStore = create<RecordingState>((set) => ({
  isRecording: false,
  steps: [],
  targetUrl: "",
  yamlContent: null,

  setRecording: (url: string) =>
    set({ isRecording: true, targetUrl: url, yamlContent: null }),

  addStep: (step: RecordedStep) =>
    set((state) => ({ steps: [...state.steps, step] })),

  appendSteps: (newSteps: RecordedStep[]) =>
    set((state) => ({ steps: [...state.steps, ...newSteps] })),

  setSteps: (steps: RecordedStep[]) => set({ steps }),

  setYaml: (yaml: string | null) => set({ yamlContent: yaml }),

  stopRecording: () => set({ isRecording: false }),

  clearSteps: () => set({ steps: [], yamlContent: null, isRecording: false }),
}));
