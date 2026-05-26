import { useState, useEffect, useCallback } from "react";
import { Card, Row, Col, Statistic, Table, Tag, App, Typography } from "antd";
import {
  DashboardOutlined, ExperimentOutlined, ThunderboltOutlined,
  HistoryOutlined, CheckCircleOutlined,
} from "@ant-design/icons";
import { useParams } from "react-router-dom";
import { useIntl } from "react-intl";
import client from "../api/client";

const { Title } = Typography;

interface DashboardStats {
  total_cases: number;
  total_plans: number;
  total_executions: number;
  pass_rate: number;
  recent_executions: Array<{
    id: number; status: string; total_cases: number;
    passed_cases: number; failed_cases: number; duration_ms: number;
    created_at: string;
  }>;
}

export default function Dashboard() {
  const { ns } = useParams<{ ns: string }>();
  const projectId = Number(ns) || 0;
  const { message } = App.useApp();
  const intl = useIntl();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(false);

  const fetchStats = useCallback(async () => {
    if (!projectId) return;
    setLoading(true);
    try { setStats(await client.get(`/projects/${projectId}/dashboard/stats`)); }
    catch { message.error(intl.formatMessage({ id: "common.networkError" })); }
    finally { setLoading(false); }
  }, [projectId, message, intl]);

  useEffect(() => { fetchStats(); }, [fetchStats]);

  const STATUS_MAP: Record<string, { color: string; label: string }> = {
    pending: { color: "default", label: intl.formatMessage({ id: "execution.pending" }) },
    running: { color: "processing", label: intl.formatMessage({ id: "execution.running" }) },
    passed: { color: "success", label: intl.formatMessage({ id: "execution.passed" }) },
    failed: { color: "error", label: intl.formatMessage({ id: "execution.failed" }) },
    broken: { color: "warning", label: intl.formatMessage({ id: "execution.broken" }) },
  };

  return (
    <div style={{ maxWidth: 1000, margin: "0 auto" }}>
      <Title level={4} style={{ marginBottom: 24, display: "flex", alignItems: "center", gap: 8 }}>
        <DashboardOutlined style={{ color: "#6C5CE7" }} /> 仪表盘
      </Title>

      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col span={6}>
          <Card loading={loading}>
            <Statistic title={intl.formatMessage({ id: "dashboard.totalCases" })} value={stats?.total_cases ?? 0}
              prefix={<ExperimentOutlined />} valueStyle={{ color: "#6C5CE7" }} />
          </Card>
        </Col>
        <Col span={6}>
          <Card loading={loading}>
            <Statistic title={intl.formatMessage({ id: "dashboard.totalPlans" })} value={stats?.total_plans ?? 0}
              prefix={<ThunderboltOutlined />} valueStyle={{ color: "#FA8C16" }} />
          </Card>
        </Col>
        <Col span={6}>
          <Card loading={loading}>
            <Statistic title={intl.formatMessage({ id: "dashboard.totalExecs" })} value={stats?.total_executions ?? 0}
              prefix={<HistoryOutlined />} valueStyle={{ color: "#1890ff" }} />
          </Card>
        </Col>
        <Col span={6}>
          <Card loading={loading}>
            <Statistic title={intl.formatMessage({ id: "dashboard.passRate" })} value={stats?.pass_rate ?? 0}
              suffix="%" prefix={<CheckCircleOutlined />}
              valueStyle={{ color: (stats?.pass_rate ?? 0) >= 80 ? "#52c41a" : "#ff4d4f" }} />
          </Card>
        </Col>
      </Row>

      <Card title={intl.formatMessage({ id: "dashboard.recentExecutions" })} loading={loading}>
        <Table
          dataSource={stats?.recent_executions || []}
          rowKey="id"
          pagination={false}
          size="small"
          locale={{ emptyText: intl.formatMessage({ id: "execution.noData" }) }}
          columns={[
            { title: "ID", dataIndex: "id", width: 60 },
            { title: intl.formatMessage({ id: "execution.status" }), dataIndex: "status", width: 80,
              render: (s: string) => {
                const cfg = STATUS_MAP[s] || { color: "default", label: s };
                return <Tag color={cfg.color}>{cfg.label}</Tag>;
              } },
            { title: "总用例", dataIndex: "total_cases", width: 70 },
            { title: intl.formatMessage({ id: "execution.passed" }), dataIndex: "passed_cases", width: 60,
              render: (v: number) => <span style={{ color: "#52c41a" }}>{v}</span> },
            { title: intl.formatMessage({ id: "execution.failed" }), dataIndex: "failed_cases", width: 60,
              render: (v: number) => <span style={{ color: v ? "#ff4d4f" : undefined }}>{v}</span> },
            { title: intl.formatMessage({ id: "execution.duration" }), dataIndex: "duration_ms", width: 80,
              render: (ms: number) => ms > 0 ? `${(ms / 1000).toFixed(1)}s` : "-" },
            { title: "时间", dataIndex: "created_at",
              render: (t: string) => new Date(t).toLocaleString("zh-CN") },
          ]}
        />
      </Card>
    </div>
  );
}
