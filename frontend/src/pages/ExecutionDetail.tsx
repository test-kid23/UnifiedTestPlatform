import { useEffect, useState, useCallback, useRef } from "react";
import { useParams, useNavigate, Link } from "react-router-dom";
import { useIntl, FormattedMessage } from "react-intl";
import {
  Button, Tag, Collapse, Timeline, Spin, Card, Typography, Space, App, Empty, Alert, Row, Col,
} from "antd";
import {
  ArrowLeftOutlined, ReloadOutlined, CheckCircleOutlined,
  CloseCircleOutlined, ExclamationCircleOutlined, ClockCircleOutlined,
  ApiOutlined, ChromeOutlined, HistoryOutlined, ThunderboltOutlined,
} from "@ant-design/icons";
import { getExecutionDetail } from "../api/executions";
import type { ExecutionDetail as ExecDetail, CaseStep } from "../api/executions";
import ConsoleLog, { type ConsoleLogEntry } from "../components/execution/ConsoleLog";

const { Title, Text } = Typography;
const { Panel } = Collapse;

const STATUS_CFG: Record<string, { color: string; icon: React.ReactNode }> = {
  passed:  { color: "#52C41A", icon: <CheckCircleOutlined /> },
  failed:  { color: "#FF4D4F", icon: <CloseCircleOutlined /> },
  broken:  { color: "#FA8C16", icon: <ExclamationCircleOutlined /> },
  running: { color: "#1890FF", icon: <ClockCircleOutlined /> },
  pending: { color: "#8B8BA7", icon: <ClockCircleOutlined /> },
  skipped: { color: "#8B8BA7", icon: <ClockCircleOutlined /> },
};

function JsonBlock({ data }: { data: unknown }) {
  if (data === null || data === undefined) return <Text type="secondary">—</Text>;
  try {
    const text = typeof data === "string" ? data : JSON.stringify(data, null, 2);
    return (
      <pre style={{ background: "#1A1A2E", color: "#E0E0E0", padding: 12, borderRadius: 6, maxHeight: 300, overflow: "auto", fontSize: 12, margin: 0 }}>
        {text}
      </pre>
    );
  } catch { return <Text style={{ wordBreak: "break-all" }}>{String(data)}</Text>; }
}

function KvList({ pairs }: { pairs: Record<string, string> }) {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 2 }}>
      {Object.entries(pairs).map(([k, v]) => (
        <div key={k} style={{ display: "flex", gap: 8, fontSize: 12 }}>
          <Text code style={{ flex: "0 0 auto", minWidth: 120 }}>{k}</Text>
          <Text style={{ wordBreak: "break-all" }}>{v}</Text>
        </div>
      ))}
    </div>
  );
}

function StatCard({ label, value, color, icon }: { label: string; value: string | number; color: string; icon?: React.ReactNode }) {
  return (
    <Card size="small" style={{ textAlign: "center", border: `1px solid ${color}20`, borderRadius: 8, background: `${color}08` }}>
      {icon && <div style={{ fontSize: 20, color, marginBottom: 4 }}>{icon}</div>}
      <Text type="secondary" style={{ fontSize: 11, textTransform: "uppercase", letterSpacing: 1 }}>{label}</Text>
      <div style={{ fontSize: 28, fontWeight: 700, color, lineHeight: "36px" }}>{value}</div>
    </Card>
  );
}

function StepDetail({ step }: { step: CaseStep }) {
  const isApi = step.type === "api";
  const st = STATUS_CFG[step.status] || STATUS_CFG.skipped;
  const hasReq = step.request && Object.keys(step.request).length > 0;
  const hasResp = step.response && Object.keys(step.response).length > 0;
  const hasVal = step.validations && step.validations.length > 0;
  const hasExt = step.extractions && Object.keys(step.extractions).length > 0;

  return (
    <Card size="small" style={{ marginBottom: 8, border: `1px solid ${st.color}20`, borderLeft: `3px solid ${st.color}` }}>
      <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: (hasReq || hasResp || hasVal || hasExt) || (step.status !== "passed" && step.message) ? 12 : 0 }}>
        {isApi ? <ApiOutlined /> : <ChromeOutlined />}
        <Text strong style={{ flex: 1 }}>
          {isApi && step.request ? `${step.request.method} ${step.request.url}` : step.message}
        </Text>
        <Tag color={st.color === "#52C41A" ? "success" : st.color === "#FF4D4F" ? "error" : st.color === "#FA8C16" ? "warning" : "default"}>
          {step.status}
        </Tag>
        <Text type="secondary" style={{ fontSize: 12 }}>{step.duration_ms.toFixed(0)} ms</Text>
      </div>

      {/* Show error message for failed/broken steps */}
      {step.status !== "passed" && step.message && (
        <Alert type="error" message={step.message} showIcon style={{ marginBottom: (hasReq || hasResp || hasVal || hasExt) ? 12 : 0, borderRadius: 6 }} />
      )}

      {(hasReq || hasResp || hasVal || hasExt) && (
        <Collapse size="small" bordered style={{ background: "#fafafa" }}
          activeKey={["req", "resp", "val", "ext"]}
          items={[
          ...(hasReq ? [{
            key: "req", label: <Text style={{ fontSize: 12, fontWeight: 600 }}><FormattedMessage id="execution.request" /></Text>,
            children: (
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {step.request!.headers && Object.keys(step.request!.headers).length > 0 && (
                  <div>
                    <Text type="secondary" style={{ fontSize: 11 }}><FormattedMessage id="execution.requestHeaders" /></Text>
                    <KvList pairs={step.request!.headers} />
                  </div>
                )}
                {step.request!.params && Object.keys(step.request!.params).length > 0 && (
                  <div>
                    <Text type="secondary" style={{ fontSize: 11 }}><FormattedMessage id="execution.requestParams" /></Text>
                    <KvList pairs={step.request!.params} />
                  </div>
                )}
                {step.request!.json !== undefined && step.request!.json !== null && (
                  <div>
                    <Text type="secondary" style={{ fontSize: 11 }}><FormattedMessage id="execution.requestBody" /></Text>
                    <JsonBlock data={step.request!.json} />
                  </div>
                )}
              </div>
            ),
          }] : []),
          ...(hasResp ? [{
            key: "resp", label: <Text style={{ fontSize: 12, fontWeight: 600 }}><FormattedMessage id="execution.response" /></Text>,
            children: (
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                <div>
                  <Tag color={step.response!.status_code < 400 ? "success" : "error"}>{step.response!.status_code}</Tag>
                  <Text type="secondary" style={{ fontSize: 11 }}> {step.response!.elapsed_ms.toFixed(0)} ms</Text>
                </div>
                {step.response!.headers && Object.keys(step.response!.headers).length > 0 && (
                  <div>
                    <Text type="secondary" style={{ fontSize: 11 }}><FormattedMessage id="execution.responseHeaders" /></Text>
                    <KvList pairs={step.response!.headers} />
                  </div>
                )}
                <div>
                  <Text type="secondary" style={{ fontSize: 11 }}><FormattedMessage id="execution.responseBody" /></Text>
                  <JsonBlock data={step.response!.body} />
                </div>
              </div>
            ),
          }] : []),
          ...(hasVal ? [{
            key: "val", label: (
              <Text style={{ fontSize: 12, fontWeight: 600 }}>
                <FormattedMessage id="execution.validations" />
                {" "}({step.validations!.filter(v => v.passed).length}/{step.validations!.length})
              </Text>
            ),
            children: (
              <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                {step.validations!.map((v, i) => (
                  <div key={i}>
                    <Tag color={v.passed ? "success" : "error"}>{v.type}</Tag>
                    <Text type="secondary" style={{ fontSize: 12 }}>
                      <FormattedMessage id="execution.expected" />: <Text code>{JSON.stringify(v.expected)}</Text>
                      {" "}<FormattedMessage id="execution.actual" />: <Text code>{JSON.stringify(v.actual)}</Text>
                    </Text>
                    {!v.passed && <div><Text type="danger" style={{ fontSize: 12 }}>{v.message}</Text></div>}
                  </div>
                ))}
              </div>
            ),
          }] : []),
          ...(hasExt ? [{
            key: "ext", label: <Text style={{ fontSize: 12, fontWeight: 600 }}><FormattedMessage id="execution.extractions" /></Text>,
            children: <KvList pairs={Object.fromEntries(Object.entries(step.extractions!).map(([k, v]) => [k, String(v)]))} />,
          }] : []),
        ]} />
      )}
    </Card>
  );
}

export default function ExecutionDetail() {
  const { ns, id } = useParams<{ ns: string; id: string }>();
  const navigate = useNavigate();
  const intl = useIntl();
  const { message } = App.useApp();
  const projectId = Number(ns);

  const [detail, setDetail] = useState<ExecDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [logEntries, setLogEntries] = useState<ConsoleLogEntry[]>([]);
  const wsRef = useRef<WebSocket | null>(null);
  const detailRef = useRef<ExecDetail | null>(null);

  // Keep detailRef in sync so WebSocket handler always has latest state
  detailRef.current = detail;

  const fetchInitialDetail = useCallback(async () => {
    if (!projectId || !id) return;
    try {
      const data = await getExecutionDetail(projectId, Number(id));
      if (data.cases && !Array.isArray(data.cases)) {
        data.cases = [];
      }
      setDetail(data);
    } catch {
      message.error("Failed to load execution detail");
    } finally {
      setLoading(false);
    }
  }, [projectId, id, message]);

  // Initial load
  useEffect(() => { fetchInitialDetail(); }, [fetchInitialDetail]);

  // WebSocket connection for real-time updates
  useEffect(() => {
    if (!projectId || !id || !detail) return;
    const isActive = detail.status === "pending" || detail.status === "running";
    if (!isActive) return;

    const wsUrl = `${window.location.protocol === "https:" ? "wss:" : "ws:"}//${window.location.host}/api/v1/projects/${projectId}/executions/${id}/ws`;
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    let eventTimeout: ReturnType<typeof setTimeout>;

    ws.onopen = () => {
      console.log("[execution-ws] connected", { executionId: id });
      // If no events received within 10s, close and re-fetch
      eventTimeout = setTimeout(() => {
        console.log("[execution-ws] no events received in 10s, closing");
        ws.close();
      }, 10_000);
    };

    ws.onerror = (e) => {
      console.error("[execution-ws] error", e);
    };

    ws.onmessage = (event) => {
      // Clear the no-event timeout since we received something
      clearTimeout(eventTimeout);

      try {
        const msg = JSON.parse(event.data);
        const current = detailRef.current;
        if (!current) return;

        if (msg.type === "execution_started") {
          // Background task acknowledged — push a log entry
          setLogEntries(prev => [...prev, {
            id: `exec_started-${Date.now()}`,
            type: "step_started",
            timestamp: new Date().toISOString(),
            stepOrder: 0,
            stepType: "api",
            description: `Execution started for case #${msg.case_id}`,
          }]);
          if (current.status === "pending") {
            setDetail({ ...current, status: "running" });
          }
        } else if (msg.type === "step_started" || msg.type === "step_completed") {
          // Build description: prefer step.description, fall back to request line
          const desc = msg.step.description
            || (msg.step.request
              ? `${msg.step.request.method || ""} ${msg.step.request.url || ""}`.trim()
              : `Step ${msg.step.order || ""}`);

          // Append to console log
          const logEntry: ConsoleLogEntry = {
            id: `${msg.type}-${msg.case_id}-${msg.step.order}-${Date.now()}`,
            type: msg.type,
            timestamp: new Date().toISOString(),
            stepOrder: msg.step.order || 0,
            stepType: msg.step.type || "api",
            status: msg.step.status,
            description: desc,
            durationMs: msg.step.duration_ms,
            request: msg.step.request,
            response: msg.step.response,
            validations: msg.step.validations,
            extractions: msg.step.extractions,
            message: msg.step.message,
          };
          setLogEntries(prev => [...prev, logEntry]);

          // Update or add the step in the matching case
          const updated = { ...current };
          // Ensure cases array exists (may be empty on first WebSocket message
          // if initial fetch returned status=running with empty result_json)
          if (!updated.cases || updated.cases.length === 0) {
            updated.cases = [{
              case_id: msg.case_id ?? 0,
              case_name: msg.case_name ?? "",
              status: "running",
              duration_ms: 0,
              summary: {},
              steps: [],
            }];
          }
          const caseIdx = 0;
          const steps = [...(updated.cases[caseIdx].steps || [])];
          const existingIdx = steps.findIndex((s) => s.order === msg.step.order);
          if (existingIdx >= 0) {
            steps[existingIdx] = { ...steps[existingIdx], ...msg.step };
          } else {
            steps.push(msg.step);
          }
          updated.cases[caseIdx] = { ...updated.cases[caseIdx], steps, status: "running" };
          setDetail(updated);
        } else if (msg.type === "case_completed") {
          // Append case completed to console log
          setLogEntries(prev => [...prev, {
            id: `case_completed-${msg.case_id}-${Date.now()}`,
            type: "case_completed",
            timestamp: new Date().toISOString(),
            stepOrder: 0,
            stepType: "api",
            status: msg.status,
            description: `Case "${msg.case_name}" ${msg.status}`,
            durationMs: msg.duration_ms,
          }]);

          const updated = { ...current };
          if (!updated.cases || updated.cases.length === 0) {
            updated.cases = [{
              case_id: msg.case_id ?? 0,
              case_name: msg.case_name ?? "",
              status: msg.status,
              duration_ms: msg.duration_ms ?? 0,
              summary: msg.summary ?? {},
              steps: msg.steps ?? [],
            }];
          } else {
            updated.cases[0] = {
              ...updated.cases[0],
              status: msg.status,
              duration_ms: msg.duration_ms,
              summary: msg.summary,
              steps: msg.steps,
            };
          }
          updated.status = msg.status;
          updated.duration_ms = msg.duration_ms;
          updated.passed_cases = msg.summary?.passed ?? 0;
          updated.failed_cases = msg.summary?.failed ?? 0;
          updated.broken_cases = msg.summary?.broken ?? 0;
          setDetail(updated);
        }
      } catch { /* ignore parse errors */ }
    };

    ws.onclose = () => {
      clearTimeout(eventTimeout);
      console.log("[execution-ws] closed, re-fetching detail");
      wsRef.current = null;
      // Refresh from API when WS closes to get final state
      fetchInitialDetail();
    };

    return () => {
      ws.close();
      wsRef.current = null;
    };
  }, [projectId, id, detail?.status, fetchInitialDetail]);

  const handleRetry = useCallback(() => {
    setLoading(true);
    setLogEntries([]);
    fetchInitialDetail();
  }, [fetchInitialDetail]);

  if (loading) {
    return <div style={{ textAlign: "center", padding: 80 }}><Spin size="large" /></div>;
  }

  if (!detail) {
    return (
      <div style={{ textAlign: "center", padding: 80 }}>
        <Empty description={intl.formatMessage({ id: "execution.noData" })} />
        <Space style={{ marginTop: 16 }}>
          <Button onClick={() => navigate(`/${ns}/executions`)}><FormattedMessage id="execution.backToList" /></Button>
          <Button type="primary" onClick={handleRetry} style={{ background: "#6C5CE7" }}><FormattedMessage id="execution.rerun" /></Button>
        </Space>
      </div>
    );
  }

  const st = STATUS_CFG[detail.status] || STATUS_CFG.pending;
  const hasFailed = detail.broken_cases > 0 || detail.failed_cases > 0;

  return (
    <div style={{ maxWidth: 1000, margin: "0 auto" }}>
      {/* Header */}
      <div style={{
        background: "#1A1A2E", borderRadius: 8, padding: "20px 28px", marginBottom: 20,
        display: "flex", alignItems: "center", justifyContent: "space-between",
      }}>
        <Space size={16}>
          <Button icon={<ArrowLeftOutlined />} onClick={() => navigate(`/${ns}/executions`)} ghost size="small" />
          <HistoryOutlined style={{ color: "#6C5CE7", fontSize: 20 }} />
          <div>
            <Title level={4} style={{ margin: 0, color: "#fff", lineHeight: "28px" }}>
              <FormattedMessage id="execution.detail" /> #{detail.id}
            </Title>
            <Text style={{ color: "#8B8BA7", fontSize: 12 }}>
              {new Date(detail.created_at).toLocaleString()}
            </Text>
          </div>
          <Tag color={st.color === "#52C41A" ? "success" : st.color === "#FF4D4F" ? "error" : st.color === "#FA8C16" ? "warning" : st.color === "#1890FF" ? "processing" : "default"}
            icon={st.icon} style={{ fontSize: 13, padding: "2px 10px" }}>
            {detail.status}
          </Tag>
        </Space>
        <Button icon={<ReloadOutlined />} onClick={handleRetry} type="primary" ghost style={{ borderColor: "#6C5CE7", color: "#6C5CE7" }}>
          <FormattedMessage id="execution.rerun" />
        </Button>
      </div>

      {/* Failure Banner */}
      {hasFailed && (
        <Alert type="error" showIcon
          message={`${detail.failed_cases + detail.broken_cases} ${intl.formatMessage({ id: "execution.failed" })}`}
          style={{ marginBottom: 16, borderRadius: 8 }} />
      )}

      {/* Pending / No-data Banner */}
      {(!detail.cases || detail.cases.length === 0) && (
        <Alert type="info" showIcon
          message={detail.status === "pending" || detail.status === "running"
            ? intl.formatMessage({ id: "execution.pendingHint" })
            : intl.formatMessage({ id: "execution.noData" })}
          style={{ marginBottom: 16, borderRadius: 8 }} />
      )}

      {/* Summary Stats */}
      <Row gutter={12} style={{ marginBottom: 20 }}>
        <Col xs={12} sm={6}><StatCard label={intl.formatMessage({ id: "execution.passed" })} value={detail.passed_cases} color="#52C41A" icon={<CheckCircleOutlined />} /></Col>
        <Col xs={12} sm={6}><StatCard label={intl.formatMessage({ id: "execution.failed" })} value={detail.failed_cases + detail.broken_cases} color={hasFailed ? "#FF4D4F" : "#8B8BA7"} icon={<CloseCircleOutlined />} /></Col>
        <Col xs={12} sm={6}><StatCard label={intl.formatMessage({ id: "execution.duration" })} value={`${(detail.duration_ms / 1000).toFixed(1)}s`} color="#6C5CE7" icon={<ClockCircleOutlined />} /></Col>
        <Col xs={12} sm={6}><StatCard label={intl.formatMessage({ id: "execution.triggerType" })} value={detail.trigger_type} color="#FA8C16" icon={<ThunderboltOutlined />} /></Col>
      </Row>

      {/* Console Log — real-time execution log */}
      <ConsoleLog entries={logEntries} loading={detail.status === "pending" || detail.status === "running"} />

      {/* Case link */}
      {detail.case_id && (
        <div style={{ marginBottom: 16 }}>
          <Text type="secondary"><FormattedMessage id="execution.caseName" />: </Text>
          <Link to={`/${ns}/cases/${detail.case_id}`}>{detail.cases[0]?.case_name || `#${detail.case_id}`}</Link>
        </div>
      )}

      {/* Cases */}
      {detail.cases.length === 0 && <Empty description={intl.formatMessage({ id: "execution.noData" })} />}

      <Collapse bordered ghost={false} activeKey={detail.cases.map((_, i) => String(i))} items={detail.cases.map((caseResult, idx) => {
        const cs = STATUS_CFG[caseResult.status] || STATUS_CFG.pending;
        return {
          key: String(idx),
          label: (
            <Space>
              <Tag color={cs.color === "#52C41A" ? "success" : cs.color === "#FF4D4F" ? "error" : "warning"} icon={cs.icon}>
                {caseResult.status}
              </Tag>
              <Text strong>{caseResult.case_name}</Text>
              <Text type="secondary" style={{ fontSize: 12 }}>
                {caseResult.steps?.length || 0} <FormattedMessage id="execution.steps" />
                {" · "}{(caseResult.duration_ms / 1000).toFixed(2)}s
              </Text>
            </Space>
          ),
          children: (
            <>
              {caseResult.error && (
                <Alert type="error" message={caseResult.error} showIcon style={{ marginBottom: 12, borderRadius: 6 }} />
              )}
              {caseResult.steps && caseResult.steps.length > 0 ? (
                <Timeline items={caseResult.steps.map((step) => {
                  const ss = STATUS_CFG[step.status] || STATUS_CFG.skipped;
                  return {
                    key: step.order,
                    color: ss.color,
                    dot: step.type === "api" ? <ApiOutlined style={{ fontSize: 12 }} /> : <ChromeOutlined style={{ fontSize: 12 }} />,
                    children: <StepDetail step={step} />,
                  };
                })} />
              ) : (
                !caseResult.error && <Empty description={intl.formatMessage({ id: "execution.noData" })} image={Empty.PRESENTED_IMAGE_SIMPLE} />
              )}
            </>
          ),
        };
      })} />
    </div>
  );
}
