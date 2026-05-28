import { describe, it, expect, vi, beforeEach } from "vitest";

vi.mock("../client", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}));

import client from "../client";
import {
  listCases,
  getCase,
  createCase,
  updateCase,
  deleteCase,
  executeCase,
} from "../cases";

describe("Case API client", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe("listCases", () => {
    it("calls GET with project id and default page/size", async () => {
      const mockCases = [
        {
          id: 1, project_id: 1, name: "登录测试", type: "api",
          description: null, yaml_content: null, tags: "smoke",
          version: 1, is_latest: true, created_by: 1, updated_by: 1,
          created_at: "2026-05-23T10:00:00", updated_at: "2026-05-23T10:00:00",
        },
      ];
      vi.mocked(client.get).mockResolvedValueOnce(mockCases);

      const result = await listCases(1);

      expect(client.get).toHaveBeenCalledWith(
        "/projects/1/cases",
        expect.objectContaining({
          params: expect.objectContaining({ page: 1, size: 20 }),
        })
      );
      expect(result).toEqual(mockCases);
    });

    it("passes filter params when provided", async () => {
      vi.mocked(client.get).mockResolvedValueOnce([]);

      await listCases(1, { type: "api", tag: "smoke", search: "login", page: 2, size: 10 });

      const callArgs = vi.mocked(client.get).mock.calls[0]!;
      expect(callArgs[1]!.params).toMatchObject({
        type: "api", tag: "smoke", search: "login", page: 2, size: 10,
      });
    });
  });

  describe("getCase", () => {
    it("calls GET with project id and case id", async () => {
      const mockCase = {
        id: 42, project_id: 1, name: "搜索测试", type: "ui",
        description: "搜索商品 UI 测试", yaml_content: "name: test",
        tags: "regression", version: 1, is_latest: true,
        created_by: 1, updated_by: 1,
        created_at: "2026-05-23T10:00:00", updated_at: "2026-05-23T10:00:00",
      };
      vi.mocked(client.get).mockResolvedValueOnce(mockCase);

      const result = await getCase(1, 42);

      expect(client.get).toHaveBeenCalledWith("/projects/1/cases/42");
      expect(result).toEqual(mockCase);
    });
  });

  describe("createCase", () => {
    it("calls POST with project id and case data", async () => {
      vi.mocked(client.post).mockResolvedValueOnce({ id: 1, name: "新用例" });

      const result = await createCase(1, {
        name: "新用例", type: "mixed", description: "描述",
        yaml_content: "name: new case", tags: "p0",
      });

      expect(client.post).toHaveBeenCalledWith("/projects/1/cases", expect.objectContaining({ name: "新用例" }));
      expect(result).toBeDefined();
    });
  });

  describe("updateCase", () => {
    it("calls PUT with project id, case id, and update data", async () => {
      vi.mocked(client.put).mockResolvedValueOnce({ id: 1, name: "改名" });

      const result = await updateCase(1, 1, { name: "改名" });

      expect(client.put).toHaveBeenCalledWith("/projects/1/cases/1", { name: "改名" });
      expect(result).toBeDefined();
    });
  });

  describe("deleteCase", () => {
    it("calls DELETE with project id and case id", async () => {
      vi.mocked(client.delete).mockResolvedValueOnce(null);

      await deleteCase(1, 1);

      expect(client.delete).toHaveBeenCalledWith("/projects/1/cases/1");
    });
  });

  describe("executeCase", () => {
    it("calls POST with project id and case id", async () => {
      vi.mocked(client.post).mockResolvedValueOnce({
        execution_id: 123,
        message: "Case execution started",
      });

      const result = await executeCase(1, 42);

      expect(client.post).toHaveBeenCalledWith("/projects/1/cases/42/execute");
      expect(result).toEqual({ execution_id: 123, message: "Case execution started" });
    });
  });
});
