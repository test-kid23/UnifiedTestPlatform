import { useRef, useEffect } from "react";
import { Typography, Tag, Collapse } from "antd";
import {
  ApiOutlined, CheckCircleOutlined,
  ExclamationCircleOutlined, ClockCircleOutlined, CaretRightOutlined,
} from "@ant-design/icons";
import type { CaseStep } from "../../api/executions";

const { Text } = Typography;

export interface ConsoleLogEntry {
  /** Unique id for React key */
  id: string;
  /** Event type */
  type: "step_started" | "step_completed" | "case_completed";
  /** ISO timestamp */
  timestamp: string;
  /** Step order (1-based) */
  stepOrder: number;
  /** "api" | "ui" */
  stepType: string;
  /** Status when completed */
  status?: string;
  /** Human-readable description */
  description: string;
  /** Duration in ms */
  durationMs?: number;
  /** Request detail from StepStarted */
  request?: CaseStep["request"];
  /** Response detail from StepCompleted */
  response?: CaseStep["response"];
  /** Validations from StepCompleted */
  validations?: CaseStep["validations"];
  /** Extractions from StepCompleted */
  extractions?: CaseStep["extractions"];
  /** Error message for failed/broken */
  message?: string;
}

function JsonBlock({ data }: { data: unknown }) {
  if (data === null || data === undefined) return <Text type="secondary">—</Text>;
  try {
    const text = typeof data === "string" ? data : JSON.stringify(data, null, 2);
    return (
      <pre style={{
        background: "#1A1A2E", color: "#E0E0E0", padding: 12, borderRadius: 6,
        maxHeight: 260, overflow: "auto", fontSize: 12, margin: 0, whiteSpace: "pre-wrap",
      }}>
        {text}
      </pre>
    );
  } catch {
    return <Text style={{ wordBreak: "break-all" }}>{String(data)}</Text>;
  }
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

interface ConsoleLogProps {
  entries: ConsoleLogEntry[];
  loading: boolean;
}

/** Color map for log entry types */
const TYPE_COLORS: Record<string, string> = {
  step_started: "#1890FF",
  step_completed: "#52C41A",
  case_completed: "#6C5CE7",
};

export default function ConsoleLog({ entries, loading }: ConsoleLogProps) {
  const bottomRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom on new entries
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [entries.length]);

  if (entries.length === 0 && !loading) {
    return null; // nothing to show
  }

  return (
    <div style={{
      marginBottom: 20, border: "1px solid #1A1A2E20", borderRadius: 8,
      background: "#FAFAFA", overflow: "hidden",
    }}>
      {/* Header */}
      <div style={{
        background: "#1A1A2E", color: "#E0E0E0", padding: "10px 20px",
        display: "flex", alignItems: "center", justifyContent: "space-between",
      }}>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <CaretRightOutlined style={{ color: "#6C5CE7", fontSize: 14 }} />
          <Text strong style={{ color: "#E0E0E0", fontSize: 13 }}>
            Console Log
          </Text>
        </div>
        {loading && (
          <Tag color="processing" style={{ margin: 0 }}>
            <ClockCircleOutlined style={{ marginRight: 4 }} />
            Running...
          </Tag>
        )}
      </div>

      {/* Log entries */}
      <div style={{ maxHeight: 500, overflow: "auto", padding: 12 }}>
        {entries.length === 0 && loading && (
          <div style={{ textAlign: "center", padding: 40, color: "#8B8BA7" }}>
            <ClockCircleOutlined style={{ fontSize: 28, marginBottom: 8 }} />
            <div style={{ fontSize: 13 }}>Waiting for execution to start...</div>
          </div>
        )}
        {entries.map((entry) => {
          const isApi = entry.stepType === "api";
          const isCompleted = entry.type === "step_completed";
          const failed = entry.status === "failed" || entry.status === "broken";
          const color = failed ? "#FF4D4F"
            : entry.status === "passed" ? "#52C41A"
            : TYPE_COLORS[entry.type] || "#8B8BA7";

          const hasReq = entry.request && Object.keys(entry.request).length > 0;
          const hasResp = entry.response && Object.keys(entry.response).length > 0;
          const hasVal = entry.validations && entry.validations.length > 0;
          const hasExt = entry.extractions && Object.keys(entry.extractions).length > 0;
          const hasDetail = hasReq || hasResp || hasVal || hasExt;

          return (
            <div key={entry.id} style={{
              borderLeft: `3px solid ${color}`,
              padding: "6px 12px",
              marginBottom: 4,
              background: "#fff",
              borderRadius: "0 6px 6px 0",
              fontSize: 13,
            }}>
              {/* Line header */}
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                {/* Icon */}
                {isApi ? <ApiOutlined style={{ color, fontSize: 12 }} />
                  : <ExclamationCircleOutlined style={{ color, fontSize: 12 }} />}

                {/* Time */}
                <Text type="secondary" style={{ fontSize: 11, flex: "0 0 auto", minWidth: 60 }}>
                  {new Date(entry.timestamp).toLocaleTimeString()}
                </Text>

                {/* Description */}
                <Text style={{ flex: 1, fontWeight: isCompleted ? 400 : 600, fontSize: 12 }}>
                  {entry.type === "step_started" ? (
                    <span style={{ color: "#1890FF" }}>&gt; {entry.description}</span>
                  ) : entry.type === "step_completed" ? (
                    <span style={{ color: failed ? "#FF4D4F" : "#52C41A" }}>
                      &lt; {entry.description}
                    </span>
                  ) : (
                    <span style={{ color: "#6C5CE7" }}>
                      &#10003; {entry.description}
                    </span>
                  )}
                </Text>

                {/* Status badge */}
                {entry.status && (
                  <Tag
                    color={failed ? "error" : entry.status === "passed" ? "success" : "processing"}
                    style={{ fontSize: 11, lineHeight: "18px", margin: 0 }}
                  >
                    {entry.status}
                  </Tag>
                )}

                {/* Duration */}
                {entry.durationMs !== undefined && (
                  <Text type="secondary" style={{ fontSize: 11, flex: "0 0 auto" }}>
                    {entry.durationMs.toFixed(0)}ms
                  </Text>
                )}
              </div>

              {/* Error message for failed/broken */}
              {entry.message && failed && (
                <div style={{
                  marginTop: 4, marginLeft: 20,
                  color: "#FF4D4F", fontSize: 12, fontFamily: "monospace",
                }}>
                  {entry.message}
                </div>
              )}

              {/* Expandable detail for step_completed */}
              {isCompleted && hasDetail && (
                <Collapse
                  size="small"
                  bordered={false}
                  style={{ marginTop: 4, marginLeft: 20, background: "#fafafa" }}
                  items={[
                    ...(hasReq ? [{
                      key: `${entry.id}-req`,
                      label: <Text style={{ fontSize: 11, fontWeight: 600 }}>Request</Text>,
                      children: (
                        <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                          {entry.request!.headers && Object.keys(entry.request!.headers).length > 0 && (
                            <KvList pairs={entry.request!.headers} />
                          )}
                          {entry.request!.json !== undefined && entry.request!.json !== null && (
                            <JsonBlock data={entry.request!.json} />
                          )}
                        </div>
                      ),
                    }] : []),
                    ...(hasResp ? [{
                      key: `${entry.id}-resp`,
                      label: (
                        <Text style={{ fontSize: 11, fontWeight: 600 }}>
                          Response{" "}
                          <Tag color={entry.response!.status_code < 400 ? "success" : "error"}
                            style={{ fontSize: 10, marginLeft: 4 }}>
                            {entry.response!.status_code}
                          </Tag>
                        </Text>
                      ),
                      children: (
                        <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                          {entry.response!.headers && Object.keys(entry.response!.headers).length > 0 && (
                            <KvList pairs={entry.response!.headers} />
                          )}
                          <JsonBlock data={entry.response!.body} />
                        </div>
                      ),
                    }] : []),
                    ...(hasVal ? [{
                      key: `${entry.id}-val`,
                      label: (
                        <Text style={{ fontSize: 11, fontWeight: 600 }}>
                          Validations ({entry.validations!.filter((v: {passed: boolean}) => v.passed).length}/{entry.validations!.length})
                        </Text>
                      ),
                      children: (
                        <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                          {entry.validations!.map((v: {passed: boolean; type: string; expected: unknown; actual: unknown; message: string}, i: number) => (
                            <div key={i} style={{ fontSize: 12 }}>
                              <Tag color={v.passed ? "success" : "error"}>{v.type}</Tag>
                              <Text type="secondary">
                                expected: <Text code>{JSON.stringify(v.expected)}</Text>
                                {" "}actual: <Text code>{JSON.stringify(v.actual)}</Text>
                              </Text>
                              {!v.passed && (
                                <div style={{ color: "#FF4D4F", fontSize: 11 }}>{v.message}</div>
                              )}
                            </div>
                          ))}
                        </div>
                      ),
                    }] : []),
                    ...(hasExt ? [{
                      key: `${entry.id}-ext`,
                      label: <Text style={{ fontSize: 11, fontWeight: 600 }}>Extractions</Text>,
                      children: (
                        <KvList pairs={Object.fromEntries(
                          Object.entries(entry.extractions!).map(([k, v]) => [k, String(v)])
                        )} />
                      ),
                    }] : []),
                  ]}
                />
              )}
            </div>
          );
        })}
        <div ref={bottomRef} />
      </div>

      {/* Summary footer */}
      {!loading && entries.length > 0 && (
        <div style={{
          borderTop: "1px solid #1A1A2E10", padding: "8px 20px",
          display: "flex", alignItems: "center", gap: 12,
        }}>
          <CheckCircleOutlined style={{ color: "#52C41A" }} />
          <Text type="secondary" style={{ fontSize: 12 }}>
            {entries.filter(e => e.type === "step_completed").length} steps completed
            {" · "}{entries.length} events
          </Text>
        </div>
      )}
    </div>
  );
}
