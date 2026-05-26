import { useState, useEffect, useCallback } from "react";
import {
  Table, Button, Space, Modal, Form, Input, App, Typography, Popconfirm,
} from "antd";
import { PlusOutlined, EditOutlined, DeleteOutlined, KeyOutlined } from "@ant-design/icons";
import { useParams } from "react-router-dom";
import { useIntl, FormattedMessage } from "react-intl";
import type { EnvVarItem, EnvVarCreate } from "../api/envVars";
import * as envVarsApi from "../api/envVars";

const { Title, Text } = Typography;

export default function EnvVars() {
  const { ns } = useParams<{ ns: string }>();
  const projectId = Number(ns) || 0;
  const { message } = App.useApp();
  const intl = useIntl();

  const [vars, setVars] = useState<EnvVarItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<EnvVarItem | null>(null);
  const [form] = Form.useForm();
  const [submitting, setSubmitting] = useState(false);

  const fetchVars = useCallback(async () => {
    if (!projectId) return;
    setLoading(true);
    try {
      const data = await envVarsApi.listEnvVars(projectId);
      setVars(data);
    } catch { message.error(intl.formatMessage({ id: "common.networkError" })); }
    finally { setLoading(false); }
  }, [projectId, message, intl]);

  useEffect(() => { fetchVars(); }, [fetchVars]);

  const handleOpenCreate = () => {
    setEditing(null);
    form.resetFields();
    setModalOpen(true);
  };

  const handleOpenEdit = (record: EnvVarItem) => {
    setEditing(record);
    form.setFieldsValue({ key: record.key, value: "", description: record.description });
    setModalOpen(true);
  };

  const handleSubmit = async () => {
    const values = await form.validateFields();
    setSubmitting(true);
    try {
      if (editing) {
        const data: { key?: string; value?: string; description?: string | null } = {};
        if (values.key !== editing.key) data.key = values.key;
        if (values.value) data.value = values.value;
        data.description = values.description || null;
        await envVarsApi.updateEnvVar(projectId, editing.id, data);
        message.success(intl.formatMessage({ id: "common.operationSuccess" }));
      } else {
        await envVarsApi.createEnvVar(projectId, values as EnvVarCreate);
        message.success(intl.formatMessage({ id: "common.operationSuccess" }));
      }
      setModalOpen(false);
      fetchVars();
    } catch { message.error(intl.formatMessage({ id: "common.operationFailed" })); }
    finally { setSubmitting(false); }
  };

  const handleDelete = async (id: number) => {
    try {
      await envVarsApi.deleteEnvVar(projectId, id);
      message.success(intl.formatMessage({ id: "common.operationSuccess" }));
      fetchVars();
    } catch { message.error(intl.formatMessage({ id: "common.operationFailed" })); }
  };

  const columns = [
    { title: intl.formatMessage({ id: "envVar.key" }), dataIndex: "key", key: "key", width: 200,
      render: (k: string) => <Text code>{k}</Text> },
    { title: intl.formatMessage({ id: "envVar.value" }), dataIndex: "value", key: "value",
      render: () => <Text type="secondary">****</Text> },
    { title: intl.formatMessage({ id: "envVar.description" }), dataIndex: "description", key: "description",
      render: (d: string | null) => d || "-" },
    {
      title: "操作", key: "actions", width: 160,
      render: (_: unknown, record: EnvVarItem) => (
        <Space size="small">
          <Button size="small" icon={<EditOutlined />} onClick={() => handleOpenEdit(record)} />
          <Popconfirm title={intl.formatMessage({ id: "envVar.deleteConfirm" })} onConfirm={() => handleDelete(record.id)}>
            <Button size="small" danger icon={<DeleteOutlined />} />
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <div style={{ maxWidth: 1000, margin: "0 auto" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 24 }}>
        <Title level={4} style={{ margin: 0, display: "flex", alignItems: "center", gap: 8 }}>
          <KeyOutlined style={{ color: "#6C5CE7" }} /> 环境变量
        </Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={handleOpenCreate}
          style={{ background: "#6C5CE7", borderColor: "#6C5CE7" }}>
          <FormattedMessage id="envVar.create" />
        </Button>
      </div>

      <Table
        dataSource={vars}
        columns={columns}
        rowKey="id"
        loading={loading}
        pagination={false}
        locale={{ emptyText: intl.formatMessage({ id: "envVar.noData" }) }}
      />

      <Modal
        title={editing ? intl.formatMessage({ id: "envVar.edit" }) : intl.formatMessage({ id: "envVar.create" })}
        open={modalOpen}
        onOk={handleSubmit}
        onCancel={() => setModalOpen(false)}
        confirmLoading={submitting}
        okText={editing ? intl.formatMessage({ id: "common.save" }) : intl.formatMessage({ id: "common.create" })}
      >
        <Form form={form} layout="vertical">
          <Form.Item name="key" label={intl.formatMessage({ id: "envVar.key" })} rules={[{ required: true, message: "请输入变量名" }]}>
            <Input placeholder={intl.formatMessage({ id: "envVar.keyPlaceholder" })} maxLength={255} />
          </Form.Item>
          <Form.Item name="value" label={intl.formatMessage({ id: "envVar.value" })}
            rules={[{ required: !editing, message: "请输入变量值" }]}
            extra={editing ? "留空则不修改原值" : undefined}>
            <Input.Password placeholder={intl.formatMessage({ id: "envVar.valuePlaceholder" })} />
          </Form.Item>
          <Form.Item name="description" label={intl.formatMessage({ id: "envVar.description" })}>
            <Input placeholder="可选描述" maxLength={500} />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
