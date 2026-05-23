import { useEffect, useState } from "react";
import { Card, Row, Col, Button, Typography, App, Spin } from "antd";
import { PlusOutlined, FolderOutlined } from "@ant-design/icons";
import { useNavigate } from "react-router-dom";
import { listProjects, type ProjectResponse } from "../api/projects";

const { Title, Text, Paragraph } = Typography;

export default function Projects() {
  const [projects, setProjects] = useState<ProjectResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();
  const { message } = App.useApp();

  useEffect(() => {
    loadProjects();
  }, []);

  const loadProjects = async () => {
    try {
      const data = await listProjects();
      setProjects(data);
    } catch {
      message.error("加载项目列表失败");
    } finally {
      setLoading(false);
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
        <Button type="primary" icon={<PlusOutlined />} onClick={() => message.info("创建项目功能将在后续版本实现")}>
          新建项目
        </Button>
      </div>

      {projects.length === 0 ? (
        <Card style={{ textAlign: "center", padding: 60 }}>
          <FolderOutlined style={{ fontSize: 48, color: "#ccc", marginBottom: 16 }} />
          <Paragraph type="secondary">暂无项目，请先创建项目</Paragraph>
          <Button type="primary" onClick={() => message.info("请在 Swagger 中创建项目: POST /api/v1/projects")}>
            如何创建项目?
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
    </div>
  );
}
