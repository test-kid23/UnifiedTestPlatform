import { useState, useEffect, useCallback } from "react";
import { Table, Button, Space, Modal, Form, Input, Select, App, Typography, Popconfirm, Tag } from "antd";
import { PlusOutlined, EditOutlined, DeleteOutlined, FileTextOutlined } from "@ant-design/icons";
import { useParams } from "react-router-dom";
import { useIntl, FormattedMessage } from "react-intl";
import * as dataFilesApi from "../api/dataFiles";
import type { DataFileItem, DataFileCreate } from "../api/dataFiles";

const { Title } = Typography;
const { TextArea } = Input;

export default function DataFiles() {
  const { ns } = useParams<{ ns: string }>();
  const projectId = Number(ns) || 0;
  const { message } = App.useApp();
  const intl = useIntl();
  const [files, setFiles] = useState<DataFileItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<DataFileItem | null>(null);
  const [form] = Form.useForm();
  const [submitting, setSubmitting] = useState(false);

  const fetchFiles = useCallback(async () => {
    if (!projectId) return;
    setLoading(true);
    try { setFiles(await dataFilesApi.listDataFiles(projectId)); }
    catch { message.error(intl.formatMessage({ id: "common.networkError" })); }
    finally { setLoading(false); }
  }, [projectId, message, intl]);

  useEffect(() => { fetchFiles(); }, [fetchFiles]);

  const handleOpenCreate = () => { setEditing(null); form.resetFields(); form.setFieldsValue({ type: "csv" }); setModalOpen(true); };
  const handleOpenEdit = (r: DataFileItem) => { setEditing(r); form.setFieldsValue(r); setModalOpen(true); };

  const handleSubmit = async () => {
    const values = await form.validateFields();
    setSubmitting(true);
    try {
      if (editing) { await dataFilesApi.updateDataFile(projectId, editing.id, values); message.success(intl.formatMessage({ id: "common.operationSuccess" })); }
      else { await dataFilesApi.createDataFile(projectId, values as DataFileCreate); message.success(intl.formatMessage({ id: "common.operationSuccess" })); }
      setModalOpen(false); fetchFiles();
    } catch { message.error(intl.formatMessage({ id: "common.operationFailed" })); }
    finally { setSubmitting(false); }
  };

  const columns = [
    { title: intl.formatMessage({ id: "dataFile.name" }), dataIndex: "name", key: "name", width: 200 },
    { title: intl.formatMessage({ id: "dataFile.type" }), dataIndex: "type", key: "type", width: 70,
      render: (t: string) => <Tag color={t === "csv" ? "blue" : "green"}>{t.toUpperCase()}</Tag> },
    { title: intl.formatMessage({ id: "dataFile.size" }), dataIndex: "content", key: "size", width: 80,
      render: (c: string) => `${c.length} B` },
    { title: "创建时间", dataIndex: "created_at", key: "time",
      render: (t: string) => new Date(t).toLocaleString("zh-CN") },
    { title: "操作", key: "actions", width: 140,
      render: (_: unknown, r: DataFileItem) => (
        <Space size="small">
          <Button size="small" icon={<EditOutlined />} onClick={() => handleOpenEdit(r)} />
          <Popconfirm title={intl.formatMessage({ id: "dataFile.deleteConfirm" })} onConfirm={async () => {
            try { await dataFilesApi.deleteDataFile(projectId, r.id); message.success(intl.formatMessage({ id: "common.operationSuccess" })); fetchFiles(); }
            catch { message.error(intl.formatMessage({ id: "common.operationFailed" })); }
          }}><Button size="small" danger icon={<DeleteOutlined />} /></Popconfirm>
        </Space>
      ) },
  ];

  return (
    <div style={{ maxWidth: 1000, margin: "0 auto" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 24 }}>
        <Title level={4} style={{ margin: 0, display: "flex", alignItems: "center", gap: 8 }}>
          <FileTextOutlined style={{ color: "#6C5CE7" }} /> 数据文件
        </Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={handleOpenCreate}
          style={{ background: "#6C5CE7", borderColor: "#6C5CE7" }}><FormattedMessage id="dataFile.create" /></Button>
      </div>
      <Table dataSource={files} columns={columns} rowKey="id" loading={loading} pagination={false}
        locale={{ emptyText: intl.formatMessage({ id: "dataFile.noData" }) }} />
      <Modal title={editing ? intl.formatMessage({ id: "dataFile.edit" }) : intl.formatMessage({ id: "dataFile.create" })} open={modalOpen} onOk={handleSubmit}
        onCancel={() => setModalOpen(false)} confirmLoading={submitting} width={640}>
        <Form form={form} layout="vertical">
          <Form.Item name="name" label={intl.formatMessage({ id: "dataFile.name" })} rules={[{ required: true }]}>
            <Input placeholder={intl.formatMessage({ id: "dataFile.namePlaceholder" })} maxLength={255} /></Form.Item>
          <Form.Item name="type" label={intl.formatMessage({ id: "dataFile.type" })} rules={[{ required: true }]}>
            <Select options={[{ value: "csv", label: "CSV" }, { value: "yaml", label: "YAML" }]} /></Form.Item>
          <Form.Item name="content" label={intl.formatMessage({ id: "dataFile.content" })}>
            <TextArea rows={10} placeholder="CSV: keyword&#10;iphone&#10;ipad&#10;&#10;YAML: - keyword: iphone" /></Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
