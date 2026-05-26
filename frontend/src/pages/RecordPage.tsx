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
import { useParams, useNavigate } from "react-router-dom";
import { useIntl, FormattedMessage } from "react-intl";
import { useAuthStore } from "../stores/useAuthStore";
import { useRecordingStore, type RecordedStep } from "../stores/useRecordingStore";
import { startRecording as startRecordingApi, stopRecording as stopRecordingApi } from "../api/recorder";
import StepList from "../components/business/StepList";

const { Title, Text } = Typography;

export default function RecordPage() {
  const { ns } = useParams<{ ns: string }>();
  const projectId = Number(ns) || 0;
  const token = useAuthStore((s) => s.token);
  const { message } = App.useApp();
  const navigate = useNavigate();
  const intl = useIntl();

  // Use store for persistent state across page navigation
  const {
    isRecording,
    steps,
    targetUrl,
    setRecording,
    appendSteps,
    setSteps,
    stopRecording,
    clearSteps,
    setYaml,
  } = useRecordingStore();

  const [urlInput, setUrlInput] = useState(targetUrl || "");
  const [isConnected, setIsConnected] = useState(false);

  const wsRef = useRef<WebSocket | null>(null);
  const stepBuffer = useRef<RecordedStep[]>([]);
  const flushTimer = useRef<ReturnType<typeof setInterval> | null>(null);

  const flushStepBuffer = useCallback(() => {
    if (stepBuffer.current.length === 0) return;
    appendSteps(stepBuffer.current);
    stepBuffer.current = [];
  }, [appendSteps]);

  // Flush buffer every 100ms to batch WebSocket steps (reduces GC pressure)
  useEffect(() => {
    const interval = setInterval(flushStepBuffer, 100);
    flushTimer.current = interval;
    return () => {
      clearInterval(interval);
      flushStepBuffer();
    };
  }, [flushStepBuffer]);

  // Sync URL input when store changes (e.g. navigating back)
  useEffect(() => {
    if (targetUrl) setUrlInput(targetUrl);
  }, [targetUrl]);

  const connectWebSocket = useCallback(() => {
    if (wsRef.current) return;
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const host = window.location.host;
    const wsUrl = `${protocol}//${host}/api/v1/projects/${ns}/recorder/ws?token=${encodeURIComponent(token || "")}`;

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
          stepBuffer.current.push(payload.data);
        }
      } catch {
        // skip malformed messages
      }
    };
    wsRef.current = ws;
  }, [ns]);

  const disconnectWebSocket = useCallback(() => {
    flushStepBuffer();
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    setIsConnected(false);
  }, [flushStepBuffer]);

  const handleStart = useCallback(async () => {
    if (!urlInput.trim()) {
      message.warning(intl.formatMessage({ id: "record.targetUrl" }));
      return;
    }
    if (!projectId) return;
    connectWebSocket();
    try {
      const result = await startRecordingApi(projectId, urlInput);
      setRecording(urlInput);
      message.success(intl.formatMessage({ id: "record.browserStarted" }));
    } catch {
      message.error(intl.formatMessage({ id: "common.networkError" }));
    }
  }, [urlInput, projectId, connectWebSocket, setRecording, message, intl]);

  const handleStop = useCallback(async () => {
    if (!projectId) return;
    try {
      const result = await stopRecordingApi(projectId);
      stopRecording(); // store: set isRecording=false
      if (result.steps) {
        setSteps(result.steps);
      }
      if (result.yaml_content) {
        setYaml(result.yaml_content);
      }
      message.success(intl.formatMessage({ id: "record.stopped" }, { count: result.steps?.length || 0 }));
    } catch {
      message.error(intl.formatMessage({ id: "common.networkError" }));
    }
    disconnectWebSocket();
  }, [projectId, disconnectWebSocket, stopRecording, setSteps, setYaml, message, intl]);

  const handleClear = useCallback(() => {
    clearSteps();
    setUrlInput("");
    disconnectWebSocket();
    message.success(intl.formatMessage({ id: "record.cleared" }));
  }, [clearSteps, disconnectWebSocket, message, intl]);

  const handleSaveAsCase = useCallback(async () => {
    if (!projectId || steps.length === 0) return;
    const yamlLines = ["name: Recorded Test", "description: Playwright recording", "type: ui", "steps:"];
    steps.forEach((s: RecordedStep) => {
      yamlLines.push(`  - action: ${s.action}`);
      if (s.selector) yamlLines.push(`    selector: "${s.selector}"`);
      if (s.value) yamlLines.push(`    value: "${s.value}"`);
    });
    const yaml = yamlLines.join("\n");
    try {
      const { createCase } = await import("../api/cases");
      const created = await createCase(projectId, {
        name: "Recorded Test",
        type: "ui",
        yaml_content: yaml,
      });
      message.success(intl.formatMessage({ id: "record.saveAsCase" }));
      navigate(`/${ns}/cases/${created.id}`);
    } catch {
      message.error(intl.formatMessage({ id: "common.operationFailed" }));
    }
  }, [projectId, ns, steps, navigate, message, intl]);

  const handleCopyYaml = useCallback(() => {
    if (steps.length === 0) {
      message.warning(intl.formatMessage({ id: "record.noSteps" }));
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
      message.success(intl.formatMessage({ id: "record.copied" }));
    }).catch(() => {
      message.info(intl.formatMessage({ id: "record.copied" }));
    });
  }, [steps, message, intl]);

  return (
    <div style={{ maxWidth: 1200, margin: "0 auto" }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 24 }}>
        <Title level={4} style={{ margin: 0, display: "flex", alignItems: "center", gap: 8 }}>
          <PlayCircleOutlined style={{ color: "#6C5CE7" }} />
          录制
        </Title>
        {steps.length > 0 && !isRecording && (
          <Button icon={<DeleteOutlined />} onClick={handleClear} danger size="small">
            <FormattedMessage id="record.clear" />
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
              <Text type="secondary" style={{ fontSize: 12 }}><FormattedMessage id="record.targetUrl" /></Text>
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
                  <FormattedMessage id="record.start" />
                </Button>
              ) : (
                <Button
                  danger
                  icon={<StopOutlined />}
                  onClick={handleStop}
                >
                  <FormattedMessage id="record.stop" />
                </Button>
              )}
            </Space>

            <div style={{ fontSize: 12, color: "#888" }}>
              WebSocket: {isConnected ? <Tag color="green"><FormattedMessage id="record.connected" /></Tag> : <Tag color="default"><FormattedMessage id="record.disconnected" /></Tag>}
              &nbsp;|&nbsp;
              状态: {isRecording ? <Tag color="red"><FormattedMessage id="record.recording" /></Tag> : <Tag color="default"><FormattedMessage id="record.idle" /></Tag>}
            </div>
          </Card>

          {!isRecording && steps.length > 0 && (
            <Card size="small">
              <Space>
                <Button
                  type="primary"
                  icon={<SaveOutlined />}
                  onClick={handleSaveAsCase}
                  style={{ background: "#6C5CE7", borderColor: "#6C5CE7" }}
                >
                  <FormattedMessage id="record.saveAsCase" />
                </Button>
                <Button icon={<SaveOutlined />} onClick={handleCopyYaml}>
                  <FormattedMessage id="record.copyYaml" />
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
            title={intl.formatMessage({ id: "record.stepsCount" }) + ` (${steps.length})`}
            size="small"
          >
            {steps.length === 0 ? (
              <div style={{ textAlign: "center", padding: 40, color: "#999" }}>
                <FormattedMessage id="record.noSteps" />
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
