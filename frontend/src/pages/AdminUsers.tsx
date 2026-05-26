import { useEffect, useState } from "react";
import {
  Table, Select, Space, Tag, Typography, Button, Modal, Input, App, Popconfirm,
} from "antd";
import { useIntl, FormattedMessage } from "react-intl";
import { listUsers, updateUser, resetPassword, type AdminUserItem } from "../api/adminUsers";

const { Text } = Typography;

export default function AdminUsers() {
  const { message, modal } = App.useApp();
  const intl = useIntl();

  const [users, setUsers] = useState<AdminUserItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(false);
  const [roleFilter, setRoleFilter] = useState<string | undefined>();
  const [searchText, setSearchText] = useState("");
  const [editModalOpen, setEditModalOpen] = useState(false);
  const [editingUser, setEditingUser] = useState<AdminUserItem | null>(null);
  const [editRole, setEditRole] = useState<string>("user");
  const [resetPwdModalOpen, setResetPwdModalOpen] = useState(false);
  const [resetPwdResult, setResetPwdResult] = useState("");

  const fetchUsers = async () => {
    setLoading(true);
    try {
      const result = await listUsers({
        page,
        size: 20,
        username: searchText || undefined,
        role: roleFilter,
      });
      setUsers(result.items);
      setTotal(result.total);
    } catch {
      message.error(intl.formatMessage({ id: "common.networkError" }));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchUsers();
  }, [page, roleFilter, searchText]);

  const handleToggleActive = async (user: AdminUserItem) => {
    try {
      await updateUser(user.id, { is_active: !user.is_active });
      message.success(intl.formatMessage({ id: "common.operationSuccess" }));
      fetchUsers();
    } catch {
      message.error(intl.formatMessage({ id: "common.operationFailed" }));
    }
  };

  const handleEditRole = async () => {
    if (!editingUser) return;
    try {
      await updateUser(editingUser.id, { role: editRole });
      message.success(intl.formatMessage({ id: "common.operationSuccess" }));
      setEditModalOpen(false);
      fetchUsers();
    } catch {
      message.error(intl.formatMessage({ id: "common.operationFailed" }));
    }
  };

  const handleResetPassword = async () => {
    if (!editingUser) return;
    try {
      const result = await resetPassword(editingUser.id);
      setResetPwdResult(result.new_password);
    } catch {
      message.error(intl.formatMessage({ id: "common.operationFailed" }));
    }
  };

  const columns = [
    { title: "ID", dataIndex: "id", width: 60 },
    {
      title: <FormattedMessage id="login.username" />,
      dataIndex: "username",
      ellipsis: true,
    },
    {
      title: <FormattedMessage id="login.email" />,
      dataIndex: "email",
      ellipsis: true,
    },
    {
      title: <FormattedMessage id="admin.role" />,
      dataIndex: "role",
      width: 100,
      render: (role: string) => (
        <Tag color={role === "admin" ? "green" : "blue"}>{role}</Tag>
      ),
    },
    {
      title: <FormattedMessage id="admin.status" />,
      dataIndex: "is_active",
      width: 100,
      render: (v: boolean) => (
        <Tag color={v ? "green" : "red"}>{v ? "启用" : "禁用"}</Tag>
      ),
    },
    {
      title: <FormattedMessage id="common.actions" />,
      key: "actions",
      width: 280,
      render: (_: unknown, record: AdminUserItem) => (
        <Space size="small">
          <Button
            size="small"
            onClick={() => {
              setEditingUser(record);
              setEditRole(record.role);
              setEditModalOpen(true);
            }}
          >
            <FormattedMessage id="admin.editRole" />
          </Button>
          <Popconfirm
            title={record.is_active ? <FormattedMessage id="admin.disableConfirm" /> : <FormattedMessage id="admin.enableConfirm" />}
            onConfirm={() => handleToggleActive(record)}
          >
            <Button size="small" danger={record.is_active}>
              {record.is_active
                ? intl.formatMessage({ id: "admin.disable" })
                : intl.formatMessage({ id: "admin.enable" })}
            </Button>
          </Popconfirm>
          <Button
            size="small"
            onClick={() => {
              setEditingUser(record);
              setResetPwdResult("");
              setResetPwdModalOpen(true);
            }}
          >
            <FormattedMessage id="admin.resetPassword" />
          </Button>
        </Space>
      ),
    },
  ];

  return (
    <div style={{ padding: 24 }}>
      <Typography.Title level={4}>
        <FormattedMessage id="admin.title" />
      </Typography.Title>

      <Space style={{ marginBottom: 16 }}>
        <Input.Search
          placeholder={intl.formatMessage({ id: "case.searchPlaceholder" })}
          allowClear
          style={{ width: 240 }}
          onSearch={setSearchText}
        />
        <Select
          allowClear
          placeholder={intl.formatMessage({ id: "admin.role" })}
          style={{ width: 120 }}
          value={roleFilter}
          onChange={setRoleFilter}
          options={[
            { label: "admin", value: "admin" },
            { label: "user", value: "user" },
          ]}
        />
      </Space>

      <Table
        rowKey="id"
        columns={columns}
        dataSource={users}
        loading={loading}
        pagination={{
          current: page,
          total,
          pageSize: 20,
          showTotal: (t) => `共 ${t} 条`,
          onChange: setPage,
        }}
      />

      <Modal
        title={<FormattedMessage id="admin.editRole" />}
        open={editModalOpen}
        onOk={handleEditRole}
        onCancel={() => setEditModalOpen(false)}
      >
        <Space direction="vertical" style={{ width: "100%" }}>
          <Text strong>{editingUser?.username}</Text>
          <Select
            value={editRole}
            onChange={setEditRole}
            style={{ width: "100%" }}
            options={[
              { label: "admin", value: "admin" },
              { label: "user", value: "user" },
            ]}
          />
        </Space>
      </Modal>

      <Modal
        title={<FormattedMessage id="admin.resetPassword" />}
        open={resetPwdModalOpen}
        onCancel={() => setResetPwdModalOpen(false)}
        footer={
          resetPwdResult
            ? [
                <Button key="close" onClick={() => setResetPwdModalOpen(false)}>
                  <FormattedMessage id="common.cancel" />
                </Button>,
              ]
            : [
                <Button key="cancel" onClick={() => setResetPwdModalOpen(false)}>
                  <FormattedMessage id="common.cancel" />
                </Button>,
                <Button key="confirm" type="primary" onClick={handleResetPassword}>
                  <FormattedMessage id="common.confirm" />
                </Button>,
              ]
        }
      >
        {resetPwdResult ? (
          <Space direction="vertical" style={{ width: "100%" }}>
            <Text><FormattedMessage id="admin.newPassword" />:</Text>
            <Input.Password value={resetPwdResult} readOnly />
            <Text type="secondary"><FormattedMessage id="admin.passwordHint" /></Text>
          </Space>
        ) : (
          <Text><FormattedMessage id="admin.resetPasswordConfirm" values={{ name: editingUser?.username }} /></Text>
        )}
      </Modal>
    </div>
  );
}
