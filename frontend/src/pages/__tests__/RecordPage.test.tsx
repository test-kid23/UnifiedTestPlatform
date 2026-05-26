import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import { IntlProvider } from "react-intl";
import zhCN from "../../i18n/zh-CN.json";

// Mock auth store
vi.mock("../../stores/useAuthStore", () => ({
  useAuthStore: vi.fn((selector?: (s: unknown) => unknown) => {
    const state = {
      token: "mock-token",
      user: { id: 1, username: "testuser" },
    };
    if (selector) return selector(state);
    return state;
  }),
}));

// Mock WebSocket globally
const MockWebSocket = vi.fn(function (this: Record<string, unknown>, _url: string) {
  this.readyState = 0;
  this.send = vi.fn();
  this.close = vi.fn();
  this.onopen = null;
  this.onclose = null;
  this.onerror = null;
  this.onmessage = null;
  Object.defineProperty(this, "readyState", {
    value: 1,
    writable: true,
  });
  return this;
}) as unknown as typeof WebSocket;

Object.defineProperty(MockWebSocket, "CONNECTING", { value: 0 });
Object.defineProperty(MockWebSocket, "OPEN", { value: 1 });
Object.defineProperty(MockWebSocket, "CLOSING", { value: 2 });
Object.defineProperty(MockWebSocket, "CLOSED", { value: 3 });

(globalThis as unknown as Record<string, unknown>).WebSocket = MockWebSocket;

import RecordPage from "../RecordPage";

function renderInRoute(path: string) {
  return render(
    <IntlProvider locale="zh-CN" messages={zhCN}>
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/:ns/record" element={<RecordPage />} />
        </Routes>
      </MemoryRouter>
    </IntlProvider>
  );
}

describe("RecordPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders URL input field", () => {
    renderInRoute("/1/record");
    expect(
      screen.getByPlaceholderText(/目标网站 URL|https?:\/\//i)
    ).toBeInTheDocument();
  });

  it("renders start recording button", () => {
    renderInRoute("/1/record");
    expect(
      screen.getByRole("button", { name: /开始录制|启动录制/i })
    ).toBeInTheDocument();
  });

  it("shows empty StepList initially", () => {
    renderInRoute("/1/record");
    expect(screen.getByText(/暂无录制步骤/i)).toBeInTheDocument();
  });

  it("shows initial recording status as stopped", () => {
    renderInRoute("/1/record");
    expect(screen.getByText("未录制")).toBeInTheDocument();
  });
});
