import { useEffect, useState } from "react";
import { Table, Select, Space, Typography, App } from "antd";
import { useParams } from "react-router-dom";
import { useIntl } from "react-intl";
import { listAuditLogs, type AuditLogItem } from "../api/auditLogs";

const { Text } = Typography;

const ACTION_LABELS: Record<string, string> = {
  create: "创建",
  update: "编辑",
  delete: "删除",
  execute: "执行",
};

const RESOURCE_LABELS: Record<string, string> = {
  case: "用例",
  plan: "计划",
  variable: "环境变量",
  file: "数据文件",
};

export default function AuditLog() {
  const { ns } = useParams<{ ns: string }>();
  const projectId = Number(ns) || 0;
  const { message } = App.useApp();
  const intl = useIntl();

  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(false);
  const [actionFilter, setActionFilter] = useState<string | undefined>();
  const [typeFilter, setTypeFilter] = useState<string | undefined>();

  const fetchLogs = async () => {
    if (!projectId) return;
    setLoading(true);
    try {
      const result = await listAuditLogs(projectId, {
        action: actionFilter,
        resource_type: typeFilter,
        page,
        size: 20,
      });
      setLogs(result.items);
      setTotal(result.total);
    } catch {
      message.error(intl.formatMessage({ id: "common.networkError" }));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLogs();
  }, [projectId, page, actionFilter, typeFilter]);

  const columns = [
    {
      title: "ID",
      dataIndex: "id",
      width: 60,
    },
    {
      title: intl.formatMessage({ id: "common.actions" }),
      dataIndex: "action",
      width: 80,
      render: (action: string) => ACTION_LABELS[action] || action,
    },
    {
      title: "资源类型",
      dataIndex: "resource_type",
      width: 100,
      render: (type: string) => RESOURCE_LABELS[type] || type,
    },
    {
      title: "资源ID",
      dataIndex: "resource_id",
      width: 80,
    },
    {
      title: "详情",
      dataIndex: "detail",
      ellipsis: true,
    },
    {
      title: "用户ID",
      dataIndex: "user_id",
      width: 80,
    },
    {
      title: "时间",
      dataIndex: "created_at",
      width: 180,
      render: (t: string) => new Date(t).toLocaleString(),
    },
  ];

  return (
    <div>
      <Space style={{ marginBottom: 16 }}>
        <Select
          allowClear
          placeholder="操作类型"
          style={{ width: 120 }}
          value={actionFilter}
          onChange={setActionFilter}
          options={Object.entries(ACTION_LABELS).map(([k, v]) => ({
            value: k,
            label: v,
          }))}
        />
        <Select
          allowClear
          placeholder="资源类型"
          style={{ width: 120 }}
          value={typeFilter}
          onChange={setTypeFilter}
          options={Object.entries(RESOURCE_LABELS).map(([k, v]) => ({
            value: k,
            label: v,
          }))}
        />
      </Space>
      <Table
        dataSource={logs}
        columns={columns}
        rowKey="id"
        loading={loading}
        size="small"
        pagination={{
          current: page,
          total,
          pageSize: 20,
          onChange: setPage,
          showTotal: (t) => `共 ${t} 条`,
        }}
      />
    </div>
  );
}
