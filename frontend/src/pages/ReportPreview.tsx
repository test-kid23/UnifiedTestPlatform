import { useState, useEffect, useCallback } from "react";
import { Spin, App, Typography, Button } from "antd";
import { ArrowLeftOutlined } from "@ant-design/icons";
import { useParams, useNavigate } from "react-router-dom";
import { useIntl, FormattedMessage } from "react-intl";
import client from "../api/client";

const { Title, Text } = Typography;

interface ReportStatus {
  available: boolean;
  url: string | null;
}

export default function ReportPreview() {
  const { ns, id: executionId } = useParams<{ ns: string; id: string }>();
  const projectId = Number(ns) || 0;
  const { message } = App.useApp();
  const navigate = useNavigate();
  const intl = useIntl();
  const [status, setStatus] = useState<ReportStatus | null>(null);
  const [loading, setLoading] = useState(true);

  const checkReport = useCallback(async () => {
    if (!projectId || !executionId) return;
    try {
      const data: ReportStatus = await client.get(
        `/projects/${projectId}/reports/${executionId}/status`
      );
      setStatus(data);
    } catch { message.error(intl.formatMessage({ id: "common.networkError" })); }
    finally { setLoading(false); }
  }, [projectId, executionId, message, intl]);

  useEffect(() => { checkReport(); }, [checkReport]);

  if (loading) return <Spin size="large" style={{ display: "block", margin: "100px auto" }} />;

  if (!status?.available) {
    return (
      <div style={{ textAlign: "center", padding: 80 }}>
        <Title level={5} type="secondary"><FormattedMessage id="execution.noReport" /></Title>
        <Text type="secondary">执行完成后系统将自动生成 Allure 报告</Text>
        <br /><br />
        <Button icon={<ArrowLeftOutlined />} onClick={() => navigate(-1)}><FormattedMessage id="common.back" /></Button>
      </div>
    );
  }

  return (
    <div style={{ height: "calc(100vh - 120px)" }}>
      <iframe
        src={status.url || undefined}
        style={{ width: "100%", height: "100%", border: "none" }}
        title="Allure Report"
      />
    </div>
  );
}
