import { useState, useEffect, useCallback } from "react";
import { Table, Tag, App, Typography, Button } from "antd";
import { HistoryOutlined, FileTextOutlined, EyeOutlined } from "@ant-design/icons";
import { useParams, useNavigate } from "react-router-dom";
import { useIntl, FormattedMessage } from "react-intl";
import type { ExecutionItem } from "../api/executions";
import * as executionsApi from "../api/executions";

const { Title } = Typography;

export default function ExecutionList() {
  const { ns } = useParams<{ ns: string }>();
  const projectId = Number(ns) || 0;
  const { message } = App.useApp();
  const navigate = useNavigate();
  const intl = useIntl();

  const [executions, setExecutions] = useState<ExecutionItem[]>([]);
  const [loading, setLoading] = useState(false);

  const fetchExecutions = useCallback(async () => {
    if (!projectId) return;
    setLoading(true);
    try { setExecutions(await executionsApi.listExecutions(projectId)); }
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
      render: (_: unknown, record: ExecutionItem) => (
        <Button size="small" type="link" icon={<FileTextOutlined />}
          onClick={(e) => { e.stopPropagation(); navigate(`/${ns}/reports/${record.id}`); }}>
          <FormattedMessage id="execution.viewReport" />
        </Button>
      ) },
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
      <Table dataSource={executions} columns={columns} rowKey="id" loading={loading}
        pagination={{ pageSize: 20 }} size="middle"
        onRow={(record) => ({
          onClick: () => navigate(`/${ns}/executions/${record.id}`),
          style: { cursor: "pointer" },
        })}
        locale={{ emptyText: intl.formatMessage({ id: "execution.noData" }) }} />
    </div>
  );
}
