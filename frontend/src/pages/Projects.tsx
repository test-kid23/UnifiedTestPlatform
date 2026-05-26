import { useEffect, useState } from "react";
import { Card, Row, Col, Button, Typography, App, Spin, Modal, Form, Input } from "antd";
import { PlusOutlined, FolderOutlined } from "@ant-design/icons";
import { useNavigate } from "react-router-dom";
import { useIntl, FormattedMessage } from "react-intl";
import { listProjects, createProject, type ProjectResponse } from "../api/projects";

const { Title, Text, Paragraph } = Typography;

export default function Projects() {
  const [projects, setProjects] = useState<ProjectResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [form] = Form.useForm();
  const navigate = useNavigate();
  const { message } = App.useApp();
  const intl = useIntl();

  useEffect(() => {
    loadProjects();
  }, []);

  const loadProjects = async () => {
    try {
      const data = await listProjects();
      setProjects(data);
    } catch {
      message.error(intl.formatMessage({ id: "common.networkError" }));
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = async (values: { name: string; description?: string }) => {
    setSubmitting(true);
    try {
      const project = await createProject(values);
      message.success(intl.formatMessage({ id: "common.operationSuccess" }));
      setModalOpen(false);
      form.resetFields();
      navigate(`/${project.id}/cases`);
    } catch {
      message.error(intl.formatMessage({ id: "common.operationFailed" }));
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div style={{ textAlign: "center", padding: 80 }}>
        <Spin size="large" />
      </div>
    );
  }

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 24 }}>
        <Title level={4} style={{ margin: 0 }}>项目列表</Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => setModalOpen(true)}>
          <FormattedMessage id="project.create" />
        </Button>
      </div>

      {projects.length === 0 ? (
        <Card style={{ textAlign: "center", padding: 60 }}>
          <FolderOutlined style={{ fontSize: 48, color: "#ccc", marginBottom: 16 }} />
          <Paragraph type="secondary"><FormattedMessage id="project.noData" /></Paragraph>
          <Button type="primary" icon={<PlusOutlined />} onClick={() => setModalOpen(true)}>
            <FormattedMessage id="project.create" />
          </Button>
        </Card>
      ) : (
        <Row gutter={[16, 16]}>
          {projects.map((project) => (
            <Col key={project.id} xs={24} sm={12} lg={8}>
              <Card
                hoverable
                onClick={() => navigate(`/${project.id}/cases`)}
                style={{ borderRadius: 10, height: "100%" }}
              >
                <Title level={5} style={{ marginTop: 0 }}>{project.name}</Title>
                <Text type="secondary">{project.description || "暂无描述"}</Text>
              </Card>
            </Col>
          ))}
        </Row>
      )}

      <Modal
        title={intl.formatMessage({ id: "project.create" })}
        open={modalOpen}
        onCancel={() => setModalOpen(false)}
        footer={null}
        destroyOnClose
      >
        <Form form={form} layout="vertical" onFinish={handleCreate}>
          <Form.Item
            name="name"
            label={intl.formatMessage({ id: "project.name" })}
            rules={[{ required: true, message: "请输入项目名称" }]}
          >
            <Input placeholder={intl.formatMessage({ id: "project.namePlaceholder" })} maxLength={100} />
          </Form.Item>
          <Form.Item name="description" label={intl.formatMessage({ id: "project.description" })}>
            <Input.TextArea placeholder="可选，简要描述项目用途" rows={3} />
          </Form.Item>
          <Form.Item style={{ marginBottom: 0, textAlign: "right" }}>
            <Button onClick={() => setModalOpen(false)} style={{ marginRight: 8 }}>
              <FormattedMessage id="common.cancel" />
            </Button>
            <Button type="primary" htmlType="submit" loading={submitting}>
              <FormattedMessage id="common.create" />
            </Button>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
