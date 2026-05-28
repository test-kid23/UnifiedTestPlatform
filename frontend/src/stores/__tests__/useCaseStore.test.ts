import { describe, it, expect, vi, beforeEach } from "vitest";

// Mock the cases API module
vi.mock("../../api/cases", () => ({
  listCases: vi.fn(),
  getCase: vi.fn(),
  createCase: vi.fn(),
  updateCase: vi.fn(),
  deleteCase: vi.fn(),
}));

import { useCaseStore } from "../useCaseStore";
import * as casesApi from "../../api/cases";

describe("useCaseStore", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    // Reset the store to initial state
    useCaseStore.setState({
      cases: [],
      loading: false,
      currentCase: null,
      filters: {},
    });
  });

  describe("initial state", () => {
    it("has empty cases array and no loading", () => {
      const state = useCaseStore.getState();
      expect(state.cases).toEqual([]);
      expect(state.loading).toBe(false);
      expect(state.currentCase).toBeNull();
      expect(state.filters).toEqual({});
    });
  });

  describe("fetchCases", () => {
    it("sets loading true, fetches cases, sets loading false", async () => {
      const mockCases = [
        {
          id: 1, project_id: 1, name: "登录", type: "api",
          description: null, yaml_content: null, tags: "smoke",
          tag_names: ["smoke"],
          version: 1, is_latest: true, created_by: 1, updated_by: 1,
          created_at: "2026-05-23T10:00:00", updated_at: "2026-05-23T10:00:00",
        },
      ];
      vi.mocked(casesApi.listCases).mockResolvedValueOnce({
        items: mockCases,
        total: 1,
        page: 1,
        size: 20,
        has_more: false,
      });

      await useCaseStore.getState().fetchCases(1);

      const state = useCaseStore.getState();
      expect(state.cases).toEqual(mockCases);
      expect(state.total).toBe(1);
      expect(state.hasMore).toBe(false);
      expect(state.loading).toBe(false);
    });

    it("passes filters to the API", async () => {
      vi.mocked(casesApi.listCases).mockResolvedValueOnce({
        items: [],
        total: 0,
        page: 1,
        size: 20,
        has_more: false,
      });
      // Set filters in store
      useCaseStore.setState({ filters: { type: "api", search: "test" } });

      await useCaseStore.getState().fetchCases(1);

      expect(casesApi.listCases).toHaveBeenCalledWith(1, {
        type: "api",
        search: "test",
        page: 1,
        size: 20,
      });
    });
  });

  describe("fetchCase", () => {
    it("fetches a single case and sets currentCase", async () => {
      const mockCase = {
        id: 42, project_id: 1, name: "搜索", type: "ui",
        description: "描述", yaml_content: "yaml: here", tags: "p0",
        tag_names: ["p0"],
        version: 1, is_latest: true, created_by: 1, updated_by: 1,
        created_at: "2026-05-23T10:00:00", updated_at: "2026-05-23T10:00:00",
      };
      vi.mocked(casesApi.getCase).mockResolvedValueOnce(mockCase);

      await useCaseStore.getState().fetchCase(1, 42);

      const state = useCaseStore.getState();
      expect(state.currentCase).toEqual(mockCase);
    });
  });

  describe("saveCase", () => {
    it("calls createCase when no id is provided", async () => {
      const newCase = {
        id: 99, project_id: 1, name: "新用例", type: "api",
        description: null, yaml_content: null, tags: null,
        tag_names: [],
        version: 1, is_latest: true, created_by: 1, updated_by: 1,
        created_at: "2026-05-23T10:00:00", updated_at: "2026-05-23T10:00:00",
      };
      vi.mocked(casesApi.createCase).mockResolvedValueOnce(newCase);

      const result = await useCaseStore.getState().saveCase(1, {
        name: "新用例",
        type: "api",
      });

      expect(casesApi.createCase).toHaveBeenCalledWith(1, {
        name: "新用例",
        type: "api",
      });
      expect(result).toEqual(newCase);
    });

    it("calls updateCase when id is provided", async () => {
      const updated = {
        id: 99, project_id: 1, name: "改名", type: "mixed",
        description: null, yaml_content: null, tags: null,
        tag_names: [],
        version: 1, is_latest: true, created_by: 1, updated_by: 1,
        created_at: "2026-05-23T10:00:00", updated_at: "2026-05-23T10:00:00",
      };
      vi.mocked(casesApi.updateCase).mockResolvedValueOnce(updated);

      const result = await useCaseStore.getState().saveCase(1, { name: "改名" }, 99);

      expect(casesApi.updateCase).toHaveBeenCalledWith(1, 99, { name: "改名" });
      expect(result).toEqual(updated);
    });
  });

  describe("deleteCase", () => {
    it("calls deleteCase API and removes from local state", async () => {
      useCaseStore.setState({
        cases: [
          { id: 1, project_id: 1, name: "保留", type: "api", description: null, yaml_content: null, tags: null, tag_names: [], version: 1, is_latest: true, created_by: 1, updated_by: 1, created_at: "", updated_at: "" },
          { id: 2, project_id: 1, name: "删除", type: "ui", description: null, yaml_content: null, tags: null, tag_names: [], version: 1, is_latest: true, created_by: 1, updated_by: 1, created_at: "", updated_at: "" },
        ],
      });
      vi.mocked(casesApi.deleteCase).mockResolvedValueOnce(undefined);

      await useCaseStore.getState().deleteCase(1, 2);

      const state = useCaseStore.getState();
      expect(state.cases).toHaveLength(1);
      expect(state.cases[0].id).toBe(1);
      expect(casesApi.deleteCase).toHaveBeenCalledWith(1, 2);
    });
  });

  describe("setFilters", () => {
    it("updates filters in state", () => {
      useCaseStore.getState().setFilters({ type: "ui", tag: "regression" });

      const state = useCaseStore.getState();
      expect(state.filters).toEqual({ type: "ui", tag: "regression" });
    });
  });

  describe("clearCurrentCase", () => {
    it("sets currentCase to null", () => {
      useCaseStore.setState({
        currentCase: { id: 1, project_id: 1, name: "x", type: "api", description: null, yaml_content: null, tags: null, tag_names: [], version: 1, is_latest: true, created_by: 1, updated_by: 1, created_at: "", updated_at: "" },
      });

      useCaseStore.getState().clearCurrentCase();

      expect(useCaseStore.getState().currentCase).toBeNull();
    });
  });
});
