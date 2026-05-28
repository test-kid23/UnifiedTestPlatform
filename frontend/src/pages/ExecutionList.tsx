import { useState, useEffect, useCallback, useMemo } from "react";
import { Table, Tag, App, Typography, Button, Segmented, Collapse, Space } from "antd";
import { HistoryOutlined, FileTextOutlined, EyeOutlined } from "@ant-design/icons";
import { useParams, useNavigate } from "react-router-dom";
import { useIntl, FormattedMessage } from "react-intl";
import type { ExecutionItem } from "../api/executions";
import * as executionsApi from "../api/executions";

const { Title } = Typography;

const LIMIT = 200;

type ViewMode = "by_case" | "by_plan";

export default function ExecutionList() {
  const { ns } = useParams<{ ns: string }>();
  const projectId = Number(ns) || 0;
  const { message } = App.useApp();
  const navigate = useNavigate();
  const intl = useIntl();

  const [executions, setExecutions] = useState<ExecutionItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [viewMode, setViewMode] = useState<ViewMode>("by_case");

  const fetchExecutions = useCallback(async () => {
    if (!projectId) return;
    setLoading(true);
    try { setExecutions(await executionsApi.listExecutions(projectId, LIMIT)); }
    catch { message.error(intl.formatMessage({ id: "common.networkError" })); }
    finally { setLoading(false); }
  }, [projectId, message, intl]);

  useEffect(() => { fetchExecutions(); }, [fetchExecutions]);

  const STATUS_MAP: Record<string, { color: string; label: string }> = {
    pending: { color: "default", label: intl.formatMessage({ id: "execution.pending" }) },
    running: { color: "processing", label: intl.formatMessage({ id: "execution.running" }) },
    passed: { color: "success", label: intl.formatMessage({ id: "execution.passed" }) },
    failed: { color: "error", label: intl.formatMessage({ id: "execution.failed" }) },
    broken: { color: "warning", label: intl.formatMessage({ id: "execution.broken" }) },
  };

  // Group executions by view mode
  const groups = useMemo(() => {
    if (viewMode === "by_case") {
      // Only single-case executions (case_id IS NOT NULL AND plan_id IS NULL)
      const singleCaseExecs = executions.filter((e) => e.case_id != null && e.plan_id == null);
      const map = new Map<number, ExecutionItem[]>();
      for (const ex of singleCaseExecs) {
        const key = ex.case_id!;
        if (!map.has(key)) map.set(key, []);
        map.get(key)!.push(ex);
      }
      return Array.from(map.entries()).map(([caseId, items]) => ({ key: `case-${caseId}`, label: `用例 #${caseId}`, items }));
    } else {
      // Plan executions (plan_id IS NOT NULL)
      const planExecs = executions.filter((e) => e.plan_id != null);
      const map = new Map<number, ExecutionItem[]>();
      for (const ex of planExecs) {
        const key = ex.plan_id!;
        if (!map.has(key)) map.set(key, []);
        map.get(key)!.push(ex);
      }
      return Array.from(map.entries()).map(([planId, items]) => ({ key: `plan-${planId}`, label: `计划 #${planId}`, items }));
    }
  }, [executions, viewMode]);

  const columns = [
    { title: "ID", dataIndex: "id", key: "id", width: 60 },
    {
      title: intl.formatMessage({ id: "execution.status" }), dataIndex: "status", key: "status", width: 80,
      render: (s: string) => {
        const cfg = STATUS_MAP[s] || { color: "default", label: s };
        return <Tag color={cfg.color}>{cfg.label}</Tag>;
      },
    },
    { title: "总用例", dataIndex: "total_cases", key: "total", width: 70 },
    { title: intl.formatMessage({ id: "execution.passed" }), dataIndex: "passed_cases", key: "passed", width: 60,
      render: (v: number) => <span style={{ color: "#52c41a" }}>{v}</span> },
    { title: intl.formatMessage({ id: "execution.failed" }), dataIndex: "failed_cases", key: "failed", width: 60,
      render: (v: number) => <span style={{ color: v ? "#ff4d4f" : undefined }}>{v}</span> },
    { title: intl.formatMessage({ id: "execution.duration" }), dataIndex: "duration_ms", key: "duration", width: 80,
      render: (ms: number) => ms > 0 ? `${(ms / 1000).toFixed(1)}s` : "-" },
    { title: intl.formatMessage({ id: "execution.triggerType" }), dataIndex: "trigger_type", key: "trigger", width: 80,
      render: (t: string) => t === "manual" ? intl.formatMessage({ id: "execution.manual" }) : t },
    { title: "时间", dataIndex: "created_at", key: "time",
      render: (t: string) => new Date(t).toLocaleString("zh-CN") },
    { title: "报告", key: "report", width: 80,
      render: (_: unknown, record: ExecutionItem) => {
        if (record.plan_id == null) {
          return <span style={{ color: "#bfbfbf" }}>--</span>;
        }
        return (
          <Button size="small" type="link" icon={<FileTextOutlined />}
            onClick={(e) => { e.stopPropagation(); navigate(`/${ns}/reports/${record.id}`); }}>
            <FormattedMessage id="execution.viewReport" />
          </Button>
        );
      }},
    { title: "", key: "detail", width: 50,
      render: (_: unknown, record: ExecutionItem) => (
        <Button size="small" type="primary" ghost icon={<EyeOutlined />}
          onClick={(e) => { e.stopPropagation(); navigate(`/${ns}/executions/${record.id}`); }}>
          <FormattedMessage id="execution.viewExecution" />
        </Button>
      ) },
  ];

  return (
    <div style={{ maxWidth: 1000, margin: "0 auto" }}>
      <div style={{ marginBottom: 24 }}>
        <Title level={4} style={{ margin: 0, display: "flex", alignItems: "center", gap: 8 }}>
          <HistoryOutlined style={{ color: "#6C5CE7" }} /> 执行历史
        </Title>
      </div>

      <Space direction="vertical" size="middle" style={{ width: "100%" }}>
        <Segmented
          value={viewMode}
          onChange={(v) => setViewMode(v as ViewMode)}
          options={[
            { value: "by_case", label: "按用例" },
            { value: "by_plan", label: "按计划" },
          ]}
        />

        {groups.length === 0 && !loading && (
          <div style={{ textAlign: "center", padding: 40, color: "#8c8c8c" }}>
            {intl.formatMessage({ id: "execution.noData" })}
          </div>
        )}

        <Collapse
          defaultActiveKey={groups.length > 0 ? [groups[0].key] : []}
          items={groups.map((g, idx) => ({
            key: g.key,
            label: (
              <span>
                {g.label}
                <Tag style={{ marginLeft: 8 }}>{g.items.length} 条记录</Tag>
                {idx === 0 && <Tag color="blue" style={{ marginLeft: 4 }}>最新</Tag>}
              </span>
            ),
            children: (
              <>
                <Table
                  dataSource={g.items}
                  columns={columns}
                  rowKey="id"
                  loading={loading}
                  pagination={false}
                  size="middle"
                  onRow={(record) => ({
                    onClick: () => navigate(`/${ns}/executions/${record.id}`),
                    style: { cursor: "pointer" },
                  })}
                />
                {g.items.length >= LIMIT && (
                  <div style={{ textAlign: "center", padding: "8px 0", color: "#faad14", fontSize: 12 }}>
                    可能存在更早的执行记录，建议使用筛选条件缩小范围
                  </div>
                )}
              </>
            ),
          }))}
        />
      </Space>
    </div>
  );
}
