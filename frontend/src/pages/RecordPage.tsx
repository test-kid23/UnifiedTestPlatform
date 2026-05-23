import { useState, useCallback, useRef, useEffect } from "react";
import {
  Card,
  Input,
  Button,
  Space,
  Tag,
  Typography,
  message,
  Row,
  Col,
} from "antd";
import {
  PlayCircleOutlined,
  StopOutlined,
  SaveOutlined,
  ReloadOutlined,
  LinkOutlined,
} from "@ant-design/icons";
import { useParams } from "react-router-dom";
import { useAuthStore } from "../stores/useAuthStore";
import StepList from "../components/business/StepList";

const { Title, Text } = Typography;

interface Step {
  action: string;
  selector: string | null;
  value: string | null;
}

const API_BASE = "/api/v1";

export default function RecordPage() {
  const { ns } = useParams<{ ns: string }>();
  const token = useAuthStore((s) => s.token);

  const [targetUrl, setTargetUrl] = useState("");
  const [isRecording, setIsRecording] = useState(false);
  const [isConnected, setIsConnected] = useState(false);
  const [steps, setSteps] = useState<Step[]>([]);
  const [proxyUrl, setProxyUrl] = useState<string | null>(null);

  const wsRef = useRef<WebSocket | null>(null);
  const stepsRef = useRef<Step[]>([]);

  // Sync steps ref
  useEffect(() => {
    stepsRef.current = steps;
  }, [steps]);

  const connectWebSocket = useCallback(() => {
    if (wsRef.current) return;
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const host = window.location.host;
    const wsUrl = `${protocol}//${host}${API_BASE}/projects/${ns}/recorder/ws`;

    const ws = new WebSocket(wsUrl);
    ws.onopen = () => setIsConnected(true);
    ws.onclose = () => {
      setIsConnected(false);
      wsRef.current = null;
    };
    ws.onerror = () => {
      setIsConnected(false);
      wsRef.current = null;
    };
    ws.onmessage = (event: MessageEvent) => {
      try {
        const payload = JSON.parse(event.data);
        if (payload.type === "step_recorded" && payload.data) {
          setSteps((prev) => [...prev, payload.data]);
        }
      } catch {
        // skip malformed messages
      }
    };
    wsRef.current = ws;
  }, [ns]);

  const disconnectWebSocket = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    setIsConnected(false);
  }, []);

  const handleStart = useCallback(async () => {
    if (!targetUrl.trim()) {
      message.warning("请输入目标网站 URL");
      return;
    }
    connectWebSocket();
    try {
      const response = await fetch(
        `${API_BASE}/projects/${ns}/recorder/start`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify({ target_url: targetUrl, port: 8888 }),
        }
      );
      const result = await response.json();
      if (result.code === 0) {
        setIsRecording(true);
        setProxyUrl(result.data?.proxy_url || `http://localhost:8888`);
        setSteps([]);
        message.success("录制已启动，请配置浏览器代理");
      } else {
        message.error(result.message || "启动录制失败");
      }
    } catch {
      message.error("网络错误，启动录制失败");
    }
  }, [targetUrl, ns, token, connectWebSocket]);

  const handleStop = useCallback(async () => {
    try {
      const response = await fetch(
        `${API_BASE}/projects/${ns}/recorder/stop`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
          },
        }
      );
      const result = await response.json();
      if (result.code === 0) {
        setIsRecording(false);
        setProxyUrl(null);
        if (result.data?.steps) {
          setSteps(result.data.steps);
        }
        message.success(`录制已停止，共捕获 ${result.data?.steps?.length || 0} 个步骤`);
      } else {
        message.error(result.message || "停止录制失败");
      }
    } catch {
      message.error("网络错误，停止录制失败");
    }
    disconnectWebSocket();
  }, [ns, token, disconnectWebSocket]);

  const handleReset = useCallback(() => {
    setSteps([]);
    setTargetUrl("");
    setProxyUrl(null);
    setIsRecording(false);
    disconnectWebSocket();
  }, [disconnectWebSocket]);

  const handleSave = useCallback(() => {
    if (steps.length === 0) {
      message.warning("没有可保存的步骤");
      return;
    }
    // Collect steps as YAML-like content for clipboard or future save flow
    const yamlLines = ["name: Recorded Test", "description: Playwright recording", "type: ui", "steps:"];
    steps.forEach((s) => {
      yamlLines.push(`  - action: ${s.action}`);
      if (s.selector) yamlLines.push(`    selector: "${s.selector}"`);
      if (s.value) yamlLines.push(`    value: "${s.value}"`);
    });
    const yaml = yamlLines.join("\n");
    navigator.clipboard.writeText(yaml).then(() => {
      message.success("YAML 内容已复制到剪贴板");
    }).catch(() => {
      message.info("请手动复制步骤内容");
    });
  }, [steps]);

  return (
    <div style={{ maxWidth: 1200, margin: "0 auto" }}>
      <Title level={4} style={{ marginBottom: 24, display: "flex", alignItems: "center", gap: 8 }}>
        <PlayCircleOutlined style={{ color: "#6C5CE7" }} />
        录制
      </Title>

      <Row gutter={24}>
        <Col xs={24} lg={10}>
          <Card
            title="录制控制"
            style={{ marginBottom: 16, height: "fit-content" }}
          >
            <Space direction="vertical" style={{ width: "100%" }} size="middle">
              <div>
                <Text strong>目标网站 URL</Text>
                <Input
                  placeholder="https://example.com"
                  value={targetUrl}
                  onChange={(e) => setTargetUrl(e.target.value)}
                  disabled={isRecording}
                  prefix={<LinkOutlined />}
                  style={{ marginTop: 8 }}
                  size="large"
                />
              </div>

              <div style={{ display: "flex", gap: 12 }}>
                {!isRecording ? (
                  <Button
                    type="primary"
                    icon={<PlayCircleOutlined />}
                    onClick={handleStart}
                    size="large"
                    style={{ flex: 1 }}
                  >
                    开始录制
                  </Button>
                ) : (
                  <Button
                    danger
                    icon={<StopOutlined />}
                    onClick={handleStop}
                    size="large"
                    style={{ flex: 1 }}
                  >
                    停止录制
                  </Button>
                )}
              </div>

              <div
                style={{
                  padding: "12px 16px",
                  background: "#fafafa",
                  borderRadius: 6,
                  border: "1px solid #f0f0f0",
                }}
              >
                <Space direction="vertical" size={4}>
                  <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                    <Text strong>状态:</Text>
                    {isRecording ? (
                      <Tag color="red" icon={<span style={{ display: "inline-block", width: 6, height: 6, borderRadius: "50%", background: "#fff", marginRight: 4 }} />}>
                        录制中 ({steps.length} 步)
                      </Tag>
                    ) : (
                      <Tag>未录制</Tag>
                    )}
                    {isConnected && (
                      <Tag color="green">已连接</Tag>
                    )}
                  </div>
                  {proxyUrl && (
                    <div>
                      <Text type="secondary" style={{ fontSize: 12 }}>
                        代理地址: {proxyUrl}
                      </Text>
                    </div>
                  )}
                </Space>
              </div>
            </Space>
          </Card>
        </Col>

        <Col xs={24} lg={14}>
          <Card
            title={`步骤列表 (${steps.length})`}
            style={{ marginBottom: 16 }}
          >
            <StepList steps={steps} />
          </Card>

          <div style={{ display: "flex", gap: 12, justifyContent: "flex-end" }}>
            <Button
              icon={<ReloadOutlined />}
              onClick={handleReset}
              disabled={isRecording}
            >
              重新录制
            </Button>
            <Button
              type="primary"
              icon={<SaveOutlined />}
              onClick={handleSave}
              disabled={isRecording || steps.length === 0}
            >
              保存为用例
            </Button>
          </div>
        </Col>
      </Row>
    </div>
  );
}
