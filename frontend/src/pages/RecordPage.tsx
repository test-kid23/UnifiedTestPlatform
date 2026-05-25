import { useState, useCallback, useRef, useEffect } from "react";
import {
  Card,
  Input,
  Button,
  Space,
  Tag,
  Typography,
  App,
  Row,
  Col,
} from "antd";
import {
  PlayCircleOutlined,
  StopOutlined,
  SaveOutlined,
  ReloadOutlined,
  DeleteOutlined,
} from "@ant-design/icons";
import { useParams } from "react-router-dom";
import { useAuthStore } from "../stores/useAuthStore";
import { useRecordingStore, type RecordedStep } from "../stores/useRecordingStore";
import StepList from "../components/business/StepList";

const { Title, Text } = Typography;

const API_BASE = "/api/v1";

export default function RecordPage() {
  const { ns } = useParams<{ ns: string }>();
  const token = useAuthStore((s) => s.token);
  const { message } = App.useApp();

  // Use store for persistent state across page navigation
  const {
    isRecording,
    steps,
    targetUrl,
    setRecording,
    addStep,
    setSteps,
    stopRecording,
    clearSteps,
    setYaml,
  } = useRecordingStore();

  const [urlInput, setUrlInput] = useState(targetUrl || "");
  const [isConnected, setIsConnected] = useState(false);

  const wsRef = useRef<WebSocket | null>(null);

  // Sync URL input when store changes (e.g. navigating back)
  useEffect(() => {
    if (targetUrl) setUrlInput(targetUrl);
  }, [targetUrl]);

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
          addStep(payload.data);
        }
      } catch {
        // skip malformed messages
      }
    };
    wsRef.current = ws;
  }, [ns, addStep]);

  const disconnectWebSocket = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    setIsConnected(false);
  }, []);

  const handleStart = useCallback(async () => {
    if (!urlInput.trim()) {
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
          body: JSON.stringify({ url: urlInput }),
        }
      );
      const result = await response.json();
      if (result.code === 0) {
        setRecording(urlInput);
        message.success("Playwright 浏览器已启动，请在浏览器中操作");
      } else {
        message.error(result.message || "启动录制失败");
      }
    } catch {
      message.error("网络错误，启动录制失败");
    }
  }, [urlInput, ns, token, connectWebSocket, setRecording, message]);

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
        stopRecording();
        if (result.data?.steps) {
          setSteps(result.data.steps);
        }
        if (result.data?.yaml_content) {
          setYaml(result.data.yaml_content);
        }
        message.success(`录制已停止，共捕获 ${result.data?.steps?.length || 0} 个步骤`);
      } else {
        message.error(result.message || "停止录制失败");
      }
    } catch {
      message.error("网络错误，停止录制失败");
    }
    disconnectWebSocket();
  }, [ns, token, disconnectWebSocket, stopRecording, setSteps, setYaml, message]);

  const handleClear = useCallback(() => {
    clearSteps();
    setUrlInput("");
    disconnectWebSocket();
    message.success("已清除录制数据");
  }, [clearSteps, disconnectWebSocket, message]);

  const handleCopyYaml = useCallback(() => {
    if (steps.length === 0) {
      message.warning("没有可保存的步骤");
      return;
    }
    const yamlLines = ["name: Recorded Test", "description: Playwright recording", "type: ui", "steps:"];
    steps.forEach((s: RecordedStep) => {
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
  }, [steps, message]);

  return (
    <div style={{ maxWidth: 1200, margin: "0 auto" }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 24 }}>
        <Title level={4} style={{ margin: 0, display: "flex", alignItems: "center", gap: 8 }}>
          <PlayCircleOutlined style={{ color: "#6C5CE7" }} />
          录制
        </Title>
        {steps.length > 0 && !isRecording && (
          <Button icon={<DeleteOutlined />} onClick={handleClear} danger size="small">
            清除步骤
          </Button>
        )}
      </div>

      <Row gutter={24}>
        {/* Control Panel */}
        <Col xs={24} lg={8}>
          <Card
            title="录制控制"
            size="small"
            style={{ marginBottom: 16 }}
          >
            <div style={{ marginBottom: 16 }}>
              <Text type="secondary" style={{ fontSize: 12 }}>目标 URL</Text>
              <Input
                placeholder="https://example.com"
                value={urlInput}
                onChange={(e) => setUrlInput(e.target.value)}
                disabled={isRecording}
                style={{ marginTop: 4 }}
              />
            </div>

            <Space style={{ marginBottom: 12 }}>
              {!isRecording ? (
                <Button
                  type="primary"
                  icon={<PlayCircleOutlined />}
                  onClick={handleStart}
                  style={{ background: "#6C5CE7", borderColor: "#6C5CE7" }}
                >
                  开始录制
                </Button>
              ) : (
                <Button
                  danger
                  icon={<StopOutlined />}
                  onClick={handleStop}
                >
                  停止录制
                </Button>
              )}
            </Space>

            <div style={{ fontSize: 12, color: "#888" }}>
              WebSocket: {isConnected ? <Tag color="green">已连接</Tag> : <Tag color="default">未连接</Tag>}
              &nbsp;|&nbsp;
              状态: {isRecording ? <Tag color="red">录制中</Tag> : <Tag color="default">空闲</Tag>}
            </div>
          </Card>

          {!isRecording && steps.length > 0 && (
            <Card size="small">
              <Space>
                <Button icon={<SaveOutlined />} onClick={handleCopyYaml}>
                  复制 YAML 到剪贴板
                </Button>
                <Button icon={<ReloadOutlined />} onClick={handleClear}>
                  重新录制
                </Button>
              </Space>
            </Card>
          )}
        </Col>

        {/* Step List */}
        <Col xs={24} lg={16}>
          <Card
            title={`录制步骤 (${steps.length})`}
            size="small"
          >
            {steps.length === 0 ? (
              <div style={{ textAlign: "center", padding: 40, color: "#999" }}>
                暂无录制步骤。输入URL并点击"开始录制"后，在打开的浏览器中操作网页。
              </div>
            ) : (
              <StepList steps={steps} />
            )}
          </Card>
        </Col>
      </Row>
    </div>
  );
}
