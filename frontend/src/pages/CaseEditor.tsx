import { useEffect, useState, useCallback, useMemo } from "react";
import {
  Input,
  Select,
  Button,
  Tag,
  Space,
  Card,
  Divider,
  App,
  Typography,
  Drawer,
  Timeline,
  Spin,
  Modal,
} from "antd";
import {
  ArrowLeftOutlined,
  SaveOutlined,
  PlayCircleOutlined,
  ApiOutlined,
  ChromeOutlined,
  MergeCellsOutlined,
  FileTextOutlined,
  HistoryOutlined,
  RollbackOutlined,
} from "@ant-design/icons";
import { useNavigate, useParams } from "react-router-dom";
import { useIntl, FormattedMessage } from "react-intl";
import { useCaseStore } from "../stores/useCaseStore";
import { executeCase } from "../api/cases";
import YamlEditor from "../components/business/YamlEditor";
import styles from "./CaseEditor.module.css";

const { Title, Text } = Typography;

// ─── Constants ───────────────────────────────────────────

const TYPE_OPTIONS = [
  { value: "api", label: "API", icon: <ApiOutlined />, color: "#6C5CE7" },
  { value: "ui", label: "UI", icon: <ChromeOutlined />, color: "#52C41A" },
  { value: "mixed", label: "Mixed", icon: <MergeCellsOutlined />, color: "#FA8C16" },
];

const TEMPLATES = [
  {
    name: "API 基础模板",
    icon: <ApiOutlined />,
    color: "#6C5CE7",
    yaml: `name: "API 测试用例"
type: api
description: "接口测试"
variables:
  base_url: "\${env.API_BASE_URL}"
steps:
  - type: api
    step: "发送请求"
    request:
      method: GET
      url: "\${base_url}/api/endpoint"
      headers:
        Content-Type: "application/json"
      json:
        key: "value"
    extract:
      - name: "token"
        jsonpath: "$.data.token"
    validators:
      - eq: ["status_code", 200]
`,
  },
  {
    name: "UI 基础模板",
    icon: <ChromeOutlined />,
    color: "#52C41A",
    yaml: `name: "UI 测试用例"
type: ui
description: "UI 自动化测试"
variables:
  base_url: "\${env.UI_BASE_URL}"
steps:
  - type: ui
    step: "打开首页"
    action: navigate
    url: "\${base_url}/"
  - type: ui
    step: "输入搜索词"
    action: fill
    selector: "input[name='q']"
    value: "测试关键词"
  - type: ui
    step: "点击搜索按钮"
    action: click
    selector: "button[type='submit']"
  - type: ui
    step: "等待结果加载"
    action: wait_for_selector
    selector: ".result-item"
  - type: ui
    step: "验证搜索结果"
    action: assert_text
    selector: ".result-item"
    expected: "预期内容"
`,
  },
  {
    name: "Mixed 混合模板",
    icon: <MergeCellsOutlined />,
    color: "#FA8C16",
    yaml: `name: "混合测试用例"
type: mixed
description: "API + UI 混合场景"
variables:
  api_base_url: "\${env.API_BASE_URL}"
  ui_base_url: "\${env.UI_BASE_URL}"
steps:
  - type: api
    step: "创建订单"
    request:
      method: POST
      url: "\${api_base_url}/api/orders"
      headers:
        Content-Type: "application/json"
      json:
        product_id: 123
    extract:
      - name: "order_id"
        jsonpath: "$.data.order_id"
    validators:
      - eq: ["status_code", 200]
  - type: ui
    step: "查看订单状态"
    action: navigate
    url: "\${ui_base_url}/orders/\${order_id}"
  - type: ui
    step: "验证支付按钮可见"
    action: assert_visible
    selector: "button.pay"
`,
  },
];

const TEMPLATE_MAP: Record<string, string> = {
  api: TEMPLATES[0].yaml,
  ui: TEMPLATES[1].yaml,
  mixed: TEMPLATES[2].yaml,
};

// ─── Component ───────────────────────────────────────────

export default function CaseEditor() {
  const { ns, id } = useParams<{ ns: string; id: string }>();
  const projectId = Number(ns) || 0;
  const navigate = useNavigate();
  const { message } = App.useApp();
  const intl = useIntl();

  const isNew = !id || id === "new";
  const caseId = isNew ? undefined : Number(id);

  const currentCase = useCaseStore((s) => s.currentCase);
  const fetchCase = useCaseStore((s) => s.fetchCase);
  const saveCase = useCaseStore((s) => s.saveCase);
  const clearCurrentCase = useCaseStore((s) => s.clearCurrentCase);
  const fetchVersions = useCaseStore((s) => s.fetchVersions);
  const versions = useCaseStore((s) => s.versions);
  const versionsLoading = useCaseStore((s) => s.versionsLoading);

  // Form state — YAML is the single source of truth for name/type
  const [tagInput, setTagInput] = useState("");
  const [tags, setTags] = useState<string[]>([]);
  const [yamlContent, setYamlContent] = useState("");
  const [saving, setSaving] = useState(false);
  const [versionsDrawerOpen, setVersionsDrawerOpen] = useState(false);

  // name and type are derived from YAML — no separate state, no regex sync
  const name = useMemo(() => {
    const match = yamlContent.match(/^name:\s*(.+)/m);
    return match ? match[1].trim() : "";
  }, [yamlContent]);

  const type = useMemo(() => {
    const match = yamlContent.match(/^type:\s*(\S+)/m);
    return match ? match[1].trim() : "api";
  }, [yamlContent]);

  // When user edits name in the form, update YAML directly
  const handleNameChange = useCallback((newName: string) => {
    setYamlContent((prev) => {
      if (/^name:/m.test(prev)) {
        return prev.replace(/^name:\s*.*/m, `name: ${newName}`);
      }
      return `name: ${newName}\n${prev}`;
    });
  }, []);

  // When user selects a different type, update YAML directly
  const handleTypeChange = useCallback((newType: string) => {
    if (isNew && TEMPLATE_MAP[newType]) {
      setYamlContent(TEMPLATE_MAP[newType]);
    } else {
      Modal.confirm({
        title: "切换用例类型",
        content: "切换类型后现有步骤可能不兼容，确定继续吗？",
        okText: "确定",
        cancelText: "取消",
        onOk: () => {
          setYamlContent((prev) => prev.replace(/^type:\s*\S+/m, `type: ${newType}`));
        },
      });
    }
  }, [isNew]);

  // Fetch existing case data
  useEffect(() => {
    if (caseId && projectId) {
      fetchCase(projectId, caseId);
    }
    return () => {
      clearCurrentCase();
    };
  }, [caseId, projectId, fetchCase, clearCurrentCase]);

  // Populate form when currentCase loads
  useEffect(() => {
    if (currentCase) {
      setTags(currentCase.tag_names || []);
      setYamlContent(currentCase.yaml_content || "");
    }
  }, [currentCase]);

  // Even without currentCase (new mode), set a default yaml
  useEffect(() => {
    if (isNew && !yamlContent) {
      setYamlContent(TEMPLATES[0].yaml);
    }
  }, [isNew]);

  const handleBack = useCallback(() => {
    navigate(`/${ns}/cases`);
  }, [navigate, ns]);

  const handleSave = useCallback(async () => {
    if (!name.trim()) {
      message.warning(intl.formatMessage({ id: "case.namePlaceholder" }));
      return;
    }
    if (!projectId) {
      message.error(intl.formatMessage({ id: "case.projectNotFound" }));
      return;
    }

    setSaving(true);
    try {
      await saveCase(
        projectId,
        {
          name: name.trim(),
          type,
          yaml_content: yamlContent,
          tags: tags.length > 0 ? tags.join(",") : undefined,
        },
        caseId
      );
      message.success(intl.formatMessage({ id: "case.saveSuccess" }));
      // Navigate back to case list
      navigate(`/${ns}/cases`);
    } catch (err: any) {
      const detail = err?.response?.data?.detail || err?.message || "未知错误";
      message.error(intl.formatMessage({ id: "case.saveFailed" }) + ": " + detail);
    } finally {
      setSaving(false);
    }
  }, [name, type, yamlContent, tags, projectId, caseId, saveCase, message, isNew, ns, navigate]);

  const handleRun = useCallback(async () => {
    if (!caseId) {
      message.warning(intl.formatMessage({ id: "case.saveBeforeRun" }));
      return;
    }
    if (!name.trim()) {
      message.warning(intl.formatMessage({ id: "case.namePlaceholder" }));
      return;
    }
    if (!projectId) {
      message.error(intl.formatMessage({ id: "case.projectNotFound" }));
      return;
    }

    // Auto-save before executing so the backend runs the latest YAML
    setSaving(true);
    try {
      await saveCase(
        projectId,
        {
          name: name.trim(),
          type,
          yaml_content: yamlContent,
          tags: tags.length > 0 ? tags.join(",") : undefined,
        },
        caseId
      );
    } catch (err: any) {
      const detail = err?.response?.data?.detail || err?.message || "未知错误";
      message.error(intl.formatMessage({ id: "case.saveFailed" }) + ": " + detail);
      setSaving(false);
      return;
    }
    setSaving(false);

    try {
      const result = await executeCase(projectId, caseId);
      message.success({
        content: (
          <span>
            {intl.formatMessage({ id: "case.runSuccess" }, { executionId: result.execution_id })}
            {" "}
            <a
              href={`/${ns}/executions/${result.execution_id}`}
              onClick={(ev) => {
                ev.preventDefault();
                navigate(`/${ns}/executions/${result.execution_id}`);
              }}
              style={{ textDecoration: "underline", cursor: "pointer" }}
            >
              {intl.formatMessage({ id: "execution.viewExecution" })}
            </a>
          </span>
        ),
      });
    } catch (err: any) {
      const detail = err?.response?.data?.detail || err?.message || "Unknown error";
      message.error(intl.formatMessage({ id: "case.runFailed" }) + ": " + detail);
    }
  }, [caseId, projectId, ns, name, type, yamlContent, tags, saveCase, message, intl, navigate]);

  const handleTagAdd = useCallback(() => {
    const trimmed = tagInput.trim();
    if (trimmed && !tags.includes(trimmed)) {
      setTags([...tags, trimmed]);
    }
    setTagInput("");
  }, [tagInput, tags]);

  const handleTagRemove = useCallback(
    (tag: string) => {
      setTags(tags.filter((t) => t !== tag));
    },
    [tags]
  );

  const handleTemplateSelect = useCallback((yaml: string) => {
    setYamlContent(yaml);
    message.success(intl.formatMessage({ id: "case.templateLoaded" }));
  }, [message]);

  const handleOpenVersions = useCallback(() => {
    if (caseId && projectId) {
      fetchVersions(projectId, caseId);
      setVersionsDrawerOpen(true);
    }
  }, [caseId, projectId, fetchVersions]);

  const handleRestoreVersion = useCallback((versionYaml: string) => {
    setYamlContent(versionYaml);
    setVersionsDrawerOpen(false);
    message.success(intl.formatMessage({ id: "case.versionRestored" }));
  }, [message]);

  return (
    <div className={styles.container}>
      {/* Header */}
      <div className={styles.header}>
        <Space>
          <Button
            type="text"
            icon={<ArrowLeftOutlined />}
            onClick={handleBack}
            style={{ color: "#595959" }}
          >
            <FormattedMessage id="case.back" />
          </Button>
          <Divider type="vertical" />
          <Title level={5} style={{ margin: 0, color: "#1A1A2E" }}>
            {isNew ? <FormattedMessage id="case.newCase" /> : <FormattedMessage id="case.editCase" />}
          </Title>
          {currentCase && (
            <Text type="secondary" style={{ fontSize: 13 }}>
              {currentCase.name}
            </Text>
          )}
        </Space>

        <Space>
          <Button
            type="primary"
            icon={<SaveOutlined />}
            onClick={handleSave}
            loading={saving}
            style={{ background: "#6C5CE7", borderColor: "#6C5CE7" }}
          >
            <FormattedMessage id="case.save" />
          </Button>
          <Button icon={<PlayCircleOutlined />} onClick={handleRun}>
            <FormattedMessage id="case.run" />
          </Button>
          {!isNew && (
            <Button icon={<HistoryOutlined />} onClick={handleOpenVersions}>
              <FormattedMessage id="case.versionHistory" />
            </Button>
          )}
        </Space>
      </div>

      {/* Split Layout */}
      <div className={styles.splitLayout}>
        {/* Left: Metadata Panel */}
        <Card className={styles.metaPanel} styles={{ body: { padding: 16, flex: 1, display: "flex", flexDirection: "column", gap: 16, overflow: "auto" } }}>
          {/* Name */}
          <div className={styles.metaField}>
            <Text type="secondary" className={styles.metaFieldLabel}>
              <FormattedMessage id="case.name" />
            </Text>
            <Input
              placeholder={intl.formatMessage({ id: "case.namePlaceholder" })}
              value={name}
              onChange={(e) => handleNameChange(e.target.value)}
              maxLength={255}
            />
          </div>

          {/* Type */}
          <div className={styles.metaField}>
            <Text type="secondary" className={styles.metaFieldLabel}>
              <FormattedMessage id="case.type" />
            </Text>
            <Select
              value={type}
              onChange={handleTypeChange}
              style={{ width: "100%" }}
              options={TYPE_OPTIONS.map((opt) => ({
                value: opt.value,
                label: (
                  <Space size={6}>
                    <span style={{ color: opt.color }}>{opt.icon}</span>
                    <span>{opt.label}</span>
                  </Space>
                ),
              }))}
            />
          </div>

          {/* Tags */}
          <div className={styles.metaField}>
            <Text type="secondary" className={styles.metaFieldLabel}>
              <FormattedMessage id="case.tags" />
            </Text>
            <div className={styles.tagsContainer}>
              {tags.map((tag) => (
                <Tag
                  key={tag}
                  closable
                  onClose={() => handleTagRemove(tag)}
                  style={{ margin: 0 }}
                >
                  {tag}
                </Tag>
              ))}
            </div>
            <Input
              placeholder={intl.formatMessage({ id: "case.tagPlaceholder" })}
              value={tagInput}
              onChange={(e) => setTagInput(e.target.value)}
              onPressEnter={handleTagAdd}
              size="small"
            />
          </div>

          <Divider style={{ margin: "8px 0" }} />

          {/* Template Library */}
          <div className={styles.metaField}>
            <Text type="secondary" className={styles.metaFieldLabel}>
              <FormattedMessage id="case.templateLib" />
            </Text>
            {TEMPLATES.map((tpl, idx) => (
              <div
                key={idx}
                className={styles.templateCard}
                style={{ borderColor: undefined }}
                onClick={() => handleTemplateSelect(tpl.yaml)}
                onMouseEnter={(e) => {
                  const el = e.currentTarget as HTMLDivElement;
                  el.style.borderColor = tpl.color;
                  el.style.background = `${tpl.color}08`;
                }}
                onMouseLeave={(e) => {
                  const el = e.currentTarget as HTMLDivElement;
                  el.style.borderColor = "#f0f0f0";
                  el.style.background = "transparent";
                }}
              >
                <span style={{ color: tpl.color, fontSize: 16 }}>
                  {tpl.icon}
                </span>
                <span>{tpl.name}</span>
              </div>
            ))}
          </div>
        </Card>

        {/* Right: YAML Editor */}
        <div className={styles.editorPanel}>
          <div className={styles.editorHeader}>
            <Space size={6}>
              <FileTextOutlined style={{ color: "#6C5CE7" }} />
              <span>YAML</span>
            </Space>
            <Text type="secondary" style={{ fontSize: 11 }}>
              {intl.formatMessage({ id: "case.yamlHint" })}
            </Text>
          </div>
          <div className={styles.editorBody}>
            <YamlEditor
              value={yamlContent}
              onChange={setYamlContent}
              onSave={handleSave}
              saving={saving}
            />
          </div>
        </div>
      </div>

      {/* Version History Drawer */}
      <Drawer
        title={intl.formatMessage({ id: "case.versionHistory" })}
        open={versionsDrawerOpen}
        onClose={() => setVersionsDrawerOpen(false)}
        width={400}
      >
        {versionsLoading ? (
          <div className={styles.versionsLoading}>
            <Spin />
          </div>
        ) : versions.length === 0 ? (
          <Text type="secondary"><FormattedMessage id="case.noVersionHistory" /></Text>
        ) : (
          <Timeline
            items={versions.map((v) => ({
              color: v.version === currentCase?.version ? "green" : "gray",
              children: (
                <div className={styles.versionItem}>
                  <div className={styles.versionHeader}>
                    <Text strong>
                      v{v.version}
                      {v.version === 1 && (
                        <Tag color="blue" style={{ marginLeft: 6, fontSize: 11 }}><FormattedMessage id="case.initialVersion" /></Tag>
                      )}
                    </Text>
                    <Text type="secondary" style={{ fontSize: 12 }}>
                      {new Date(v.created_at).toLocaleString()}
                    </Text>
                  </div>
                  <div style={{ marginTop: 4 }}>
                    <Text type="secondary" style={{ fontSize: 12 }}>
                      {v.name}
                    </Text>
                  </div>
                  <Space size={8} style={{ marginTop: 6 }}>
                    <Button
                      size="small"
                      type="link"
                      onClick={() => {
                        setYamlContent(v.yaml_content || "");
                        setVersionsDrawerOpen(false);
                      }}
                    >
                      <FormattedMessage id="case.viewVersion" />
                    </Button>
                    <Button
                      size="small"
                      type="link"
                      icon={<RollbackOutlined />}
                      onClick={() => handleRestoreVersion(v.yaml_content || "")}
                    >
                      <FormattedMessage id="case.restoreVersion" />
                    </Button>
                  </Space>
                </div>
              ),
            }))}
          />
        )}
      </Drawer>
    </div>
  );
}
