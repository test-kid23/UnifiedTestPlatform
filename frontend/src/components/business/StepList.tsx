import { Table, Empty, Tag } from "antd";
import type { ColumnsType } from "antd/es/table";

interface Step {
  action: string;
  selector: string | null;
  value: string | null;
}

const ACTION_COLORS: Record<string, string> = {
  navigate: "blue",
  click: "green",
  fill: "orange",
  select_option: "purple",
  press: "cyan",
  hover: "magenta",
  wait_for_selector: "geekblue",
  wait_for_timeout: "geekblue",
  screenshot: "red",
};

const columns: ColumnsType<Step> = [
  {
    title: "#",
    key: "index",
    width: 50,
    render: (_: unknown, __: Step, index: number) => index + 1,
  },
  {
    title: "动作",
    dataIndex: "action",
    key: "action",
    width: 140,
    render: (action: string) => (
      <Tag color={ACTION_COLORS[action] || "default"}>{action}</Tag>
    ),
  },
  {
    title: "选择器",
    dataIndex: "selector",
    key: "selector",
    ellipsis: true,
    render: (selector: string | null) =>
      selector ? (
        <code style={{ fontSize: 12 }}>{selector}</code>
      ) : (
        <span style={{ color: "#bfbfbf" }}>—</span>
      ),
  },
  {
    title: "值",
    dataIndex: "value",
    key: "value",
    width: 160,
    ellipsis: true,
    render: (value: string | null) =>
      value || <span style={{ color: "#bfbfbf" }}>—</span>,
  },
];

interface StepListProps {
  steps: Step[];
}

export default function StepList({ steps }: StepListProps) {
  if (steps.length === 0) {
    return (
      <Empty
        description="暂无录制步骤"
        style={{ padding: 48 }}
      />
    );
  }

  return (
    <Table
      columns={columns}
      dataSource={steps.map((s, i) => ({ ...s, key: i }))}
      pagination={false}
      size="small"
      scroll={{ y: 400 }}
      locale={{ emptyText: "暂无录制步骤" }}
    />
  );
}
