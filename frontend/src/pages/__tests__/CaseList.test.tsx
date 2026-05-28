import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { IntlProvider } from "react-intl";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import zhCN from "../../i18n/zh-CN.json";

// Mock dependencies — use vi.fn() inline (vitest hoists vi.mock, so no top-level vars)
vi.mock("../../api/cases", () => ({
  listCases: vi.fn().mockResolvedValue({
    items: [
      { id: 1, name: "登录接口测试", project_id: 1, type: "api", description: null, yaml_content: null, tags: "smoke", tag_names: ["smoke"], version: 1, is_latest: true, created_by: 1, updated_by: 1, created_at: "2026-05-23T10:00:00", updated_at: "2026-05-23T10:00:00" },
      { id: 2, name: "搜索商品", project_id: 1, type: "ui", description: null, yaml_content: null, tags: "regression", tag_names: ["regression"], version: 1, is_latest: true, created_by: 1, updated_by: 1, created_at: "2026-05-23T10:00:00", updated_at: "2026-05-23T10:00:00" },
    ],
    total: 2, page: 1, size: 200, has_more: false,
  }),
  deleteCase: vi.fn().mockResolvedValue(undefined),
  executeCase: vi.fn().mockResolvedValue({ execution_id: 1, message: "OK" }),
  getTags: vi.fn().mockResolvedValue([]),
}));

vi.mock("../../api/collections", () => ({
  listCollections: vi.fn().mockResolvedValue([]),
  createCollection: vi.fn().mockResolvedValue({}),
  updateCollection: vi.fn().mockResolvedValue({}),
  deleteCollection: vi.fn().mockResolvedValue(undefined),
}));

vi.mock("../../stores/useCaseStore", () => ({
  useCaseStore: vi.fn(),
}));

import CaseList from "../CaseList";
import { useCaseStore } from "../../stores/useCaseStore";
import * as casesApi from "../../api/cases";

// Helper to set mock store state
function mockStoreState(overrides: Record<string, unknown> = {}) {
  const defaults = {
    cases: [],
    loading: false,
    filters: {},
    fetchCases: vi.fn(),
    deleteCase: vi.fn(),
    setFilters: vi.fn(),
  };
  (useCaseStore as unknown as ReturnType<typeof vi.fn>).mockImplementation(
    (selector?: (s: unknown) => unknown) => {
      const state = { ...defaults, ...overrides };
      if (selector) return selector(state);
      return state;
    }
  );
}

function renderInRoute(path: string) {
  return render(
    <IntlProvider locale="zh-CN" messages={zhCN}>
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/:ns/cases" element={<CaseList />} />
        </Routes>
      </MemoryRouter>
    </IntlProvider>
  );
}

describe("CaseList", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders search input and new case button", () => {
    mockStoreState();

    renderInRoute("/1/cases");

    expect(screen.getByPlaceholderText("搜索用例名称")).toBeInTheDocument();
    expect(screen.getByText("创建用例")).toBeInTheDocument();
  });

  it("renders empty state when no cases", () => {
    mockStoreState({ cases: [], loading: false });

    renderInRoute("/1/cases");

    expect(screen.getByText("暂无测试用例")).toBeInTheDocument();
  });

  it("renders case cards when cases exist", () => {
    mockStoreState({
      cases: [
        {
          id: 1, project_id: 1, name: "登录接口测试", type: "api",
          description: "验证登录", yaml_content: null, tags: "smoke,p0",
          tag_names: ["smoke", "p0"],
          version: 1, is_latest: true, created_by: 1, updated_by: 1,
          created_at: "2026-05-23T10:00:00", updated_at: "2026-05-23T10:00:00",
        },
        {
          id: 2, project_id: 1, name: "搜索商品", type: "ui",
          description: null, yaml_content: null, tags: "regression",
          tag_names: ["regression"],
          version: 1, is_latest: true, created_by: 1, updated_by: 1,
          created_at: "2026-05-23T10:00:00", updated_at: "2026-05-23T10:00:00",
        },
      ],
      loading: false,
    });

    renderInRoute("/1/cases");

    expect(screen.getByText("登录接口测试")).toBeInTheDocument();
    expect(screen.getByText("搜索商品")).toBeInTheDocument();
  });

  it("fetches cases when opening collection create modal", async () => {
    mockStoreState({ cases: [], loading: false });
    renderInRoute("/1/cases");

    // Reset call count from initial render (CaseSelector fetches on mount)
    vi.mocked(casesApi.listCases).mockClear();

    // Switch to collections tab
    fireEvent.click(screen.getByText("用例集合"));

    // Click "新建集合"
    fireEvent.click(screen.getByText("新建集合"));

    // CaseSelector calls listCases with paginated params
    await waitFor(() => {
      expect(casesApi.listCases).toHaveBeenCalledWith(1, { page: 1, size: 50 });
    });
  });
});
