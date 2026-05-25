import { useEffect, useState, useCallback } from "react";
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
} from "antd";
import {
  ArrowLeftOutlined,
  SaveOutlined,
  PlayCircleOutlined,
  ApiOutlined,
  ChromeOutlined,
  MergeCellsOutlined,
  FileTextOutlined,
} from "@ant-design/icons";
import { useNavigate, useParams } from "react-router-dom";
import { useCaseStore } from "../stores/useCaseStore";
import YamlEditor from "../components/business/YamlEditor";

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
    yaml: `name: API 测试用例
type: api
description: API 接口测试
variables:
  base_url: "\${BASE_URL}"
steps:
  - step: 发送请求
    request:
      method: POST
      url: "\${base_url}/api/endpoint"
      headers:
        Content-Type: application/json
      json:
        key: value
    extract:
      token: "\${RESPONSE.token}"
    assert:
      - path: "\${STATUS}"
        operator: eq
        expect: 200
`,
  },
  {
    name: "UI 基础模板",
    icon: <ChromeOutlined />,
    color: "#52C41A",
    yaml: `name: UI 测试用例
type: ui
description: UI 自动化测试
variables:
  base_url: "\${BASE_URL}"
steps:
  - step: 打开页面
    action: navigate
    url: "\${base_url}"
  - step: 执行操作
    action: fill
    selector: "\${SELECTOR}"
    value: "输入内容"
  - step: 点击按钮
    action: click
    selector: "button[type=submit]"
  - step: 验证结果
    action: assert
    selector: ".result"
    text: "预期内容"
`,
  },
];

// ─── Styles ──────────────────────────────────────────────

const containerStyle: React.CSSProperties = {
  display: "flex",
  flexDirection: "column",
  height: "calc(100vh - 140px)",
  gap: 0,
};

const headerStyle: React.CSSProperties = {
  display: "flex",
  justifyContent: "space-between",
  alignItems: "center",
  marginBottom: 16,
};

const splitLayoutStyle: React.CSSProperties = {
  display: "flex",
  flex: 1,
  gap: 16,
  minHeight: 0,
};

const metaPanelStyle: React.CSSProperties = {
  width: 300,
  flexShrink: 0,
  display: "flex",
  flexDirection: "column",
  gap: 16,
};

const editorPanelStyle: React.CSSProperties = {
  flex: 1,
  display: "flex",
  flexDirection: "column",
  minWidth: 0,
  border: "1px solid #f0f0f0",
  borderRadius: 8,
  overflow: "hidden",
};

const editorHeaderStyle: React.CSSProperties = {
  padding: "8px 16px",
  background: "#fafafa",
  borderBottom: "1px solid #f0f0f0",
  display: "flex",
  alignItems: "center",
  justifyContent: "space-between",
  fontSize: 13,
  color: "#595959",
};

const metaFieldStyle: React.CSSProperties = {
  display: "flex",
  flexDirection: "column",
  gap: 6,
};

const templateCard = (color: string): React.CSSProperties => ({
  padding: "10px 12px",
  border: "1px solid #f0f0f0",
  borderRadius: 6,
  cursor: "pointer",
  transition: "all 0.2s ease",
  display: "flex",
  alignItems: "center",
  gap: 8,
  fontSize: 13,
  color: "#595959",
});

// ─── Component ───────────────────────────────────────────

export default function CaseEditor() {
  const { ns, id } = useParams<{ ns: string; id: string }>();
  const projectId = Number(ns) || 0;
  const navigate = useNavigate();
  const { message } = App.useApp();

  const isNew = !id || id === "new";
  const caseId = isNew ? undefined : Number(id);

  const currentCase = useCaseStore((s) => s.currentCase);
  const fetchCase = useCaseStore((s) => s.fetchCase);
  const saveCase = useCaseStore((s) => s.saveCase);
  const clearCurrentCase = useCaseStore((s) => s.clearCurrentCase);

  // Form state
  const [name, setName] = useState("");
  const [type, setType] = useState<string>("api");
  const [tagInput, setTagInput] = useState("");
  const [tags, setTags] = useState<string[]>([]);
  const [yamlContent, setYamlContent] = useState("");
  const [saving, setSaving] = useState(false);

  // Sync YAML type field when dropdown changes
  const handleTypeChange = useCallback((newType: string) => {
    setType(newType);
    setYamlContent((prev) => prev.replace(/^type:\s*\S+/m, `type: ${newType}`));
  }, []);

  // Sync YAML name field when input changes
  const handleNameChange = useCallback((newName: string) => {
    setName(newName);
    setYamlContent((prev) => prev.replace(/^name:\s*.*/m, `name: ${newName}`));
  }, []);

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
      setName(currentCase.name);
      setType(currentCase.type);
      setTags(
        currentCase.tags
          ? currentCase.tags.split(",").map((t) => t.trim()).filter(Boolean)
          : []
      );
      setYamlContent(currentCase.yaml_content || "");
    }
  }, [currentCase]);

  // Even without currentCase (new mode), set a default yaml
  useEffect(() => {
    if (isNew && !yamlContent) {
      const defaultYaml = TEMPLATES[0].yaml;
      setYamlContent(defaultYaml);
      // Parse default template to set initial form fields
      const nameMatch = defaultYaml.match(/^name:\s*(.+)/m);
      const typeMatch = defaultYaml.match(/^type:\s*(.+)/m);
      if (nameMatch) setName(nameMatch[1].trim());
      if (typeMatch) setType(typeMatch[1].trim());
    }
  }, [isNew]);

  const handleBack = useCallback(() => {
    navigate(`/${ns}/cases`);
  }, [navigate, ns]);

  const handleSave = useCallback(async () => {
    if (!name.trim()) {
      message.warning("请输入用例名称");
      return;
    }
    if (!projectId) {
      message.error("未找到项目ID，请从项目页面进入");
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
          tags: tags.join(",") || undefined,
        },
        caseId
      );
      message.success("保存成功");
      // Navigate back to case list
      navigate(`/${ns}/cases`);
    } catch (err: any) {
      const detail = err?.response?.data?.detail || err?.message || "未知错误";
      message.error(`保存失败: ${detail}`);
    } finally {
      setSaving(false);
    }
  }, [name, type, yamlContent, tags, projectId, caseId, saveCase, message, isNew, ns, navigate]);

  const handleRun = useCallback(() => {
    message.info("执行功能将在后续版本实现");
  }, [message]);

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
    // Also sync form fields from template
    const nameMatch = yaml.match(/^name:\s*(.+)/m);
    const typeMatch = yaml.match(/^type:\s*(.+)/m);
    if (nameMatch) setName(nameMatch[1].trim());
    if (typeMatch) setType(typeMatch[1].trim());
    message.success("模板已加载");
  }, [message]);

  return (
    <div style={containerStyle}>
      {/* Header */}
      <div style={headerStyle}>
        <Space>
          <Button
            type="text"
            icon={<ArrowLeftOutlined />}
            onClick={handleBack}
            style={{ color: "#595959" }}
          >
            返回列表
          </Button>
          <Divider type="vertical" />
          <Title level={5} style={{ margin: 0, color: "#1A1A2E" }}>
            {isNew ? "新建用例" : "编辑用例"}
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
            保存
          </Button>
          <Button icon={<PlayCircleOutlined />} onClick={handleRun}>
            运行
          </Button>
        </Space>
      </div>

      {/* Split Layout */}
      <div style={splitLayoutStyle}>
        {/* Left: Metadata Panel */}
        <Card style={metaPanelStyle} styles={{ body: { padding: 16, flex: 1, display: "flex", flexDirection: "column", gap: 16, overflow: "auto" } }}>
          {/* Name */}
          <div style={metaFieldStyle}>
            <Text type="secondary" style={{ fontSize: 12, fontWeight: 500 }}>
              用例名称
            </Text>
            <Input
              placeholder="用例名称"
              value={name}
              onChange={(e) => handleNameChange(e.target.value)}
              maxLength={255}
            />
          </div>

          {/* Type */}
          <div style={metaFieldStyle}>
            <Text type="secondary" style={{ fontSize: 12, fontWeight: 500 }}>
              用例类型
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
          <div style={metaFieldStyle}>
            <Text type="secondary" style={{ fontSize: 12, fontWeight: 500 }}>
              标签
            </Text>
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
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
              placeholder="输入标签后按回车添加"
              value={tagInput}
              onChange={(e) => setTagInput(e.target.value)}
              onPressEnter={handleTagAdd}
              size="small"
            />
          </div>

          <Divider style={{ margin: "8px 0" }} />

          {/* Template Library */}
          <div style={metaFieldStyle}>
            <Text
              type="secondary"
              style={{ fontSize: 12, fontWeight: 500, marginBottom: 4 }}
            >
              模板库
            </Text>
            {TEMPLATES.map((tpl, idx) => (
              <div
                key={idx}
                style={templateCard(tpl.color)}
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
        <div style={editorPanelStyle}>
          <div style={editorHeaderStyle}>
            <Space size={6}>
              <FileTextOutlined style={{ color: "#6C5CE7" }} />
              <span>YAML</span>
            </Space>
            <Text type="secondary" style={{ fontSize: 11 }}>
              Ctrl+S 保存
            </Text>
          </div>
          <div style={{ flex: 1, minHeight: 0 }}>
            <YamlEditor
              value={yamlContent}
              onChange={setYamlContent}
              onSave={handleSave}
              saving={saving}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
