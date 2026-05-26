import { create } from "zustand";
import type { CaseResponse, CaseCreate, CaseUpdate, CaseListParams, CaseVersionResponse } from "../api/cases";
import * as casesApi from "../api/cases";

// ─── Types ───────────────────────────────────────────────

interface CaseFilters {
  type?: string;
  tag?: string;
  search?: string;
  page?: number;
  size?: number;
}

interface CaseState {
  cases: CaseResponse[];
  total: number;
  hasMore: boolean;
  loading: boolean;
  currentCase: CaseResponse | null;
  filters: CaseFilters;
  versions: CaseVersionResponse[];
  versionsLoading: boolean;

  // Actions
  fetchCases: (projectId: number) => Promise<void>;
  fetchCase: (projectId: number, caseId: number) => Promise<void>;
  saveCase: (
    projectId: number,
    data: CaseCreate | CaseUpdate,
    caseId?: number
  ) => Promise<CaseResponse>;
  deleteCase: (projectId: number, caseId: number) => Promise<void>;
  setFilters: (filters: Partial<CaseFilters>) => void;
  clearCurrentCase: () => void;
  fetchVersions: (projectId: number, caseId: number) => Promise<void>;
  clearVersions: () => void;
}

// ─── Store ───────────────────────────────────────────────

export const useCaseStore = create<CaseState>((set, get) => ({
  cases: [],
  total: 0,
  hasMore: false,
  loading: false,
  currentCase: null,
  filters: {},
  versions: [],
  versionsLoading: false,

  fetchCases: async (projectId: number) => {
    set({ loading: true });
    try {
      const { filters } = get();
      const params: CaseListParams = {
        page: filters.page ?? 1,
        size: filters.size ?? 20,
      };
      if (filters.type) params.type = filters.type;
      if (filters.tag) params.tag = filters.tag;
      if (filters.search) params.search = filters.search;

      const result = await casesApi.listCases(projectId, params);
      set({
        cases: result.items,
        total: result.total,
        hasMore: result.has_more,
        loading: false,
      });
    } catch {
      set({ loading: false });
      throw new Error("Failed to fetch cases");
    }
  },

  fetchCase: async (projectId: number, caseId: number) => {
    const caseData = await casesApi.getCase(projectId, caseId);
    set({ currentCase: caseData });
  },

  saveCase: async (
    projectId: number,
    data: CaseCreate | CaseUpdate,
    caseId?: number
  ) => {
    if (caseId !== undefined) {
      const updated = await casesApi.updateCase(projectId, caseId, data as CaseUpdate);
      set({ currentCase: updated });
      return updated;
    } else {
      const created = await casesApi.createCase(projectId, data as CaseCreate);
      return created;
    }
  },

  deleteCase: async (projectId: number, caseId: number) => {
    await casesApi.deleteCase(projectId, caseId);
    const { cases } = get();
    set({ cases: cases.filter((c) => c.id !== caseId) });
  },

  setFilters: (filters: Partial<CaseFilters>) => {
    set((state) => ({ filters: { ...state.filters, ...filters } }));
  },

  clearCurrentCase: () => {
    set({ currentCase: null, versions: [] });
  },

  fetchVersions: async (projectId: number, caseId: number) => {
    set({ versionsLoading: true });
    try {
      const result = await casesApi.getCaseVersions(projectId, caseId);
      set({ versions: result, versionsLoading: false });
    } catch {
      set({ versionsLoading: false });
    }
  },

  clearVersions: () => {
    set({ versions: [] });
  },
}));
