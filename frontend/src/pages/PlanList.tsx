import { useState, useEffect, useCallback, useRef } from "react";
import {
  Table, Button, Space, Modal, Form, Input, Select, App, Typography, Popconfirm, Tag, Divider,
} from "antd";
import {
  PlusOutlined, PlayCircleOutlined, EditOutlined, DeleteOutlined, ThunderboltOutlined,
} from "@ant-design/icons";
import { useParams, useNavigate } from "react-router-dom";
import { useIntl, FormattedMessage } from "react-intl";
import type { PlanItem, PlanCreate } from "../api/plans";
import * as plansApi from "../api/plans";
import * as casesApi from "../api/cases";
import * as collectionsApi from "../api/collections";

const { Title } = Typography;

export default function PlanList() {
  const { ns } = useParams<{ ns: string }>();
  const projectId = Number(ns) || 0;
  const { message } = App.useApp();
  const intl = useIntl();
  const navigate = useNavigate();

  const [plans, setPlans] = useState<PlanItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [availableCases, setAvailableCases] = useState<{ id: number; name: string }[]>([]);
  const [casePage, setCasePage] = useState(1);
  const [caseSearch, setCaseSearch] = useState("");
  const caseSeqRef = useRef(0);
  const loadingCasesRef = useRef(false);
  const [collections, setCollections] = useState<collectionsApi.CollectionResponse[]>([]);
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<PlanItem | null>(null);
  const [form] = Form.useForm();
  const [submitting, setSubmitting] = useState(false);

  const fetchPlans = useCallback(async () => {
    if (!projectId) return;
    setLoading(true);
    try { setPlans(await plansApi.listPlans(projectId)); }
    catch { message.error(intl.formatMessage({ id: "common.networkError" })); }
    finally { setLoading(false); }
  }, [projectId, message]);

  const fetchCases = useCallback(async (page: number, search: string) => {
    if (!projectId || loadingCasesRef.current) return;
    const seq = ++caseSeqRef.current;
    loadingCasesRef.current = true;
    try {
      const result = await casesApi.listCases(projectId, { page, size: 50, ...(search ? { search } : {}) });
      if (seq !== caseSeqRef.current) return;
      const mapped = result.items.map((c) => ({ id: c.id, name: c.name }));
      if (page === 1) {
        setAvailableCases(mapped);
      } else {
        setAvailableCases((prev) => [...prev, ...mapped]);
      }
    } catch { /* non-critical */ }
    finally { loadingCasesRef.current = false; }
  }, [projectId]);

  const fetchCollections = useCallback(async () => {
    if (!projectId) return;
    try { setCollections(await collectionsApi.listCollections(projectId)); }
    catch { /* non-critical */ }
  }, [projectId]);

  useEffect(() => { fetchPlans(); fetchCases(1, ""); fetchCollections(); }, [fetchPlans, fetchCases, fetchCollections]);

  const handleSearchCases = useCallback((keyword: string) => {
    setCaseSearch(keyword);
    setCasePage(1);
    fetchCases(1, keyword);
  }, [fetchCases]);

  const handlePopupScroll = useCallback((e: React.UIEvent<HTMLDivElement>) => {
    const el = e.target as HTMLDivElement;
    if (el.scrollHeight - el.scrollTop <= el.clientHeight + 10) {
      const nextPage = casePage + 1;
      setCasePage(nextPage);
      fetchCases(nextPage, caseSearch);
    }
  }, [casePage, caseSearch, fetchCases]);

  const handleCollectionSelect = useCallback((collectionId: number) => {
    const col = collections.find((c) => c.id === collectionId);
    if (col) {
      const currentIds: number[] = form.getFieldValue("case_ids") || [];
      const merged = [...new Set([...currentIds, ...col.case_ids])];
      form.setFieldsValue({ case_ids: merged });
    }
  }, [collections, form]);

  const handleOpenCreate = () => {
    setEditing(null);
    form.resetFields();
    form.setFieldsValue({ case_ids: [] });
    setModalOpen(true);
  };

  const handleOpenEdit = (record: PlanItem) => {
    setEditing(record);
    form.setFieldsValue({
      name: record.name,
      description: record.description,
      case_ids: record.case_ids,
      setup_case_id: record.setup_case_id,
    });
    setModalOpen(true);
  };

  const handleSubmit = async () => {
    const values = await form.validateFields();
    setSubmitting(true);
    try {
      if (editing) {
        await plansApi.updatePlan(projectId, editing.id, values);
        message.success(intl.formatMessage({ id: "common.operationSuccess" }));
      } else {
        await plansApi.createPlan(projectId, values as PlanCreate);
        message.success(intl.formatMessage({ id: "common.operationSuccess" }));
      }
      setModalOpen(false);
      fetchPlans();
    } catch { message.error(intl.formatMessage({ id: "common.operationFailed" })); }
    finally { setSubmitting(false); }
  };

  const handleDelete = async (id: number) => {
    try { await plansApi.deletePlan(projectId, id); message.success(intl.formatMessage({ id: "common.operationSuccess" })); fetchPlans(); }
    catch { message.error(intl.formatMessage({ id: "common.operationFailed" })); }
  };

  const handleExecute = async (planId: number) => {
    try {
      await plansApi.executePlan(projectId, planId);
      message.success(intl.formatMessage({ id: "plan.executeSuccess" }));
      navigate(`/${ns}/executions`);
    } catch { message.error(intl.formatMessage({ id: "common.operationFailed" })); }
  };

  const columns = [
    { title: intl.formatMessage({ id: "plan.name" }), dataIndex: "name", key: "name", width: 200 },
    { title: intl.formatMessage({ id: "plan.description" }), dataIndex: "description", key: "description",
      render: (d: string | null) => d || "-" },
    { title: intl.formatMessage({ id: "plan.cases" }), dataIndex: "case_ids", key: "cases", width: 80,
      render: (ids: number[]) => <Tag color="purple">{ids?.length || 0}</Tag> },
    { title: intl.formatMessage({ id: "plan.retry" }), dataIndex: "retry_count", key: "retry", width: 60,
      render: (v: number) => v > 0 ? <Tag color="orange">{v}</Tag> : <Tag>0</Tag> },
    {
      title: "操作", key: "actions", width: 240,
      render: (_: unknown, record: PlanItem) => (
        <Space size="small">
          <Button size="small" icon={<PlayCircleOutlined />}
            onClick={() => handleExecute(record.id)} type="primary"
            style={{ background: "#6C5CE7", borderColor: "#6C5CE7" }}>
            <FormattedMessage id="plan.execute" />
          </Button>
          <Button size="small" icon={<EditOutlined />} onClick={() => handleOpenEdit(record)} />
          <Popconfirm title={intl.formatMessage({ id: "plan.deleteConfirm" })} onConfirm={() => handleDelete(record.id)}>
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
          <ThunderboltOutlined style={{ color: "#6C5CE7" }} /> <FormattedMessage id="nav.plans" />
        </Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={handleOpenCreate}
          style={{ background: "#6C5CE7", borderColor: "#6C5CE7" }}>
          <FormattedMessage id="plan.create" />
        </Button>
      </div>

      <Table dataSource={plans} columns={columns} rowKey="id" loading={loading}
        pagination={false} locale={{ emptyText: intl.formatMessage({ id: "plan.noData" }) }} />

      <Modal
        title={editing ? intl.formatMessage({ id: "plan.edit" }) : intl.formatMessage({ id: "plan.create" })}
        open={modalOpen}
        onOk={handleSubmit}
        onCancel={() => setModalOpen(false)}
        confirmLoading={submitting}
        okText={editing ? intl.formatMessage({ id: "common.save" }) : intl.formatMessage({ id: "common.create" })}
        width={560}
      >
        <Form form={form} layout="vertical">
          <Form.Item name="name" label={intl.formatMessage({ id: "plan.name" })} rules={[{ required: true, message: intl.formatMessage({ id: "plan.namePlaceholder" }) }]}>
            <Input placeholder={intl.formatMessage({ id: "plan.namePlaceholder" })} maxLength={255} />
          </Form.Item>
          <Form.Item name="description" label={intl.formatMessage({ id: "plan.description" })}>
            <Input.TextArea placeholder={intl.formatMessage({ id: "plan.description" })} rows={2} />
          </Form.Item>
          <Form.Item name="case_ids" label={intl.formatMessage({ id: "plan.cases" })}>
            <Select mode="multiple" placeholder={intl.formatMessage({ id: "plan.cases" })}
              showSearch
              onSearch={handleSearchCases}
              onPopupScroll={handlePopupScroll}
              filterOption={false}
              options={availableCases.map((c) => ({ value: c.id, label: c.name }))} />
          </Form.Item>
          <Form.Item name="setup_case_id" label="前置用例（可选）">
            <Select
              placeholder="选择前置用例（如登录获取 token）"
              allowClear
              showSearch
              onSearch={handleSearchCases}
              onPopupScroll={handlePopupScroll}
              filterOption={false}
              options={availableCases.map((c) => ({ value: c.id, label: c.name }))}
            />
          </Form.Item>
          {collections.length > 0 && (
            <Form.Item label="用例集（可选）">
              <Select
                placeholder="选择用例集，自动添加到用例列表"
                allowClear
                options={collections.map((c) => ({ value: c.id, label: `${c.name} (${c.case_ids.length}条)` }))}
                onChange={handleCollectionSelect}
                value={undefined}
              />
            </Form.Item>
          )}
          <Form.Item name="retry_count" label={intl.formatMessage({ id: "plan.retry" })} initialValue={0}>
            <Select options={[
              { value: 0, label: "不重试" },
              { value: 1, label: "重试 1 次" },
              { value: 2, label: "重试 2 次" },
              { value: 3, label: "重试 3 次" },
            ]} />
          </Form.Item>
          <Form.Item name="cron_expression" label={intl.formatMessage({ id: "plan.cron" })} extra="例如: */30 * * * * (每30分钟), 0 9 * * * (每天9点)">
            <Input placeholder={intl.formatMessage({ id: "plan.cronPlaceholder" })} maxLength={100} />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
