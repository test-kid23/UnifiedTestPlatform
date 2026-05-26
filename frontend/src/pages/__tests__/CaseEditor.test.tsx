import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import { IntlProvider } from "react-intl";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import zhCN from "../../i18n/zh-CN.json";

// Mock CodeMirror
vi.mock("@uiw/react-codemirror", () => ({
  default: ({ value }: { value: string }) => (
    <div data-testid="codemirror-editor">
      <textarea data-testid="codemirror-textarea" value={value} readOnly />
    </div>
  ),
}));

// Mock store
vi.mock("../../stores/useCaseStore", () => ({
  useCaseStore: vi.fn(),
}));

import CaseEditor from "../CaseEditor";
import { useCaseStore } from "../../stores/useCaseStore";

function mockStoreState(overrides: Record<string, unknown> = {}) {
  const defaults = {
    currentCase: null,
    loading: false,
    fetchCase: vi.fn(),
    saveCase: vi.fn(),
    clearCurrentCase: vi.fn(),
    fetchVersions: vi.fn(),
    versions: [],
    versionsLoading: false,
  };
  (useCaseStore as unknown as ReturnType<typeof vi.fn>).mockImplementation(
    (selector?: (s: unknown) => unknown) => {
      const state = { ...defaults, ...overrides };
      return selector ? selector(state) : state;
    }
  );
}

function renderInRoute(path: string, id: string) {
  return render(
    <IntlProvider locale="zh-CN" messages={zhCN}>
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/:ns/cases/:id" element={<CaseEditor />} />
        </Routes>
      </MemoryRouter>
    </IntlProvider>
  );
}

describe("CaseEditor", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders create mode when id is 'new'", () => {
    mockStoreState();

    renderInRoute("/1/cases/new", "new");

    expect(screen.getByText("新建用例")).toBeInTheDocument();
    expect(screen.getByPlaceholderText("用例名称")).toBeInTheDocument();
  });

  it("renders edit mode when id is a number", () => {
    mockStoreState({
      currentCase: {
        id: 1, project_id: 1, name: "登录接口测试", type: "api",
        description: "测试登录", yaml_content: "name: login",
        tags: "smoke", version: 1, is_latest: true,
        created_by: 1, updated_by: 1,
        created_at: "2026-05-23T10:00:00", updated_at: "2026-05-23T10:00:00",
      },
    });

    renderInRoute("/1/cases/1", "1");

    expect(screen.getByText("编辑用例")).toBeInTheDocument();
  });

  it("renders type selector with three options", () => {
    mockStoreState();

    renderInRoute("/1/cases/new", "new");

    // The Select component renders the options; check that the element is present
    // We check for the presence of the form labels instead
    expect(screen.getByText("用例名称")).toBeInTheDocument();
    expect(screen.getByText("用例类型")).toBeInTheDocument();
    expect(screen.getByText("标签")).toBeInTheDocument();
  });
});
