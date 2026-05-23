import { useState } from "react";
import {
  Form,
  Input,
  Button,
  Card,
  Tabs,
  App,
  Typography,
} from "antd";
import { UserOutlined, LockOutlined, MailOutlined } from "@ant-design/icons";
import { useNavigate } from "react-router-dom";
import { useAuthStore } from "../stores/useAuthStore";

const { Title } = Typography;

type TabKey = "login" | "register";

export default function Login() {
  const [activeTab, setActiveTab] = useState<TabKey>("login");
  const [loginForm] = Form.useForm();
  const [registerForm] = Form.useForm();
  const { message } = App.useApp();
  const navigate = useNavigate();
  const { login, register, loading } = useAuthStore();

  const handleLogin = async (values: { username: string; password: string }) => {
    try {
      await login(values.username, values.password);
      message.success("登录成功");
      navigate("/projects", { replace: true });
    } catch {
      message.error("登录失败，请检查用户名和密码");
    }
  };

  const handleRegister = async (values: {
    username: string;
    email: string;
    password: string;
  }) => {
    try {
      await register(values.username, values.email, values.password);
      message.success("注册成功");
      navigate("/projects", { replace: true });
    } catch {
      message.error("注册失败，请重试");
    }
  };

  const tabItems = [
    {
      key: "login",
      label: "登录",
      children: (
        <Form
          form={loginForm}
          onFinish={handleLogin}
          layout="vertical"
          size="large"
        >
          <Form.Item
            name="username"
            rules={[{ required: true, message: "请输入用户名" }]}
          >
            <Input prefix={<UserOutlined />} placeholder="用户名" />
          </Form.Item>
          <Form.Item
            name="password"
            rules={[{ required: true, message: "请输入密码" }]}
          >
            <Input.Password prefix={<LockOutlined />} placeholder="密码" />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" loading={loading} block>
              登录
            </Button>
          </Form.Item>
        </Form>
      ),
    },
    {
      key: "register",
      label: "注册",
      children: (
        <Form
          form={registerForm}
          onFinish={handleRegister}
          layout="vertical"
          size="large"
        >
          <Form.Item
            name="username"
            rules={[{ required: true, message: "请输入用户名" }]}
          >
            <Input prefix={<UserOutlined />} placeholder="用户名" />
          </Form.Item>
          <Form.Item
            name="email"
            rules={[
              { required: true, message: "请输入邮箱" },
              { type: "email", message: "请输入有效的邮箱地址" },
            ]}
          >
            <Input prefix={<MailOutlined />} placeholder="邮箱" />
          </Form.Item>
          <Form.Item
            name="password"
            rules={[{ required: true, min: 6, message: "密码至少6个字符" }]}
          >
            <Input.Password prefix={<LockOutlined />} placeholder="密码" />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" loading={loading} block>
              注册
            </Button>
          </Form.Item>
        </Form>
      ),
    },
  ];

  return (
    <div style={containerStyle}>
      <Card style={cardStyle} styles={{ body: { padding: "32px" } }}>
        <Title
          level={2}
          style={{
            textAlign: "center",
            marginBottom: 24,
            color: "#1A1A2E",
          }}
        >
          统一测试平台
        </Title>
        <Tabs
          activeKey={activeTab}
          onChange={(key) => setActiveTab(key as TabKey)}
          centered
          items={tabItems}
        />
      </Card>
    </div>
  );
}

const containerStyle: React.CSSProperties = {
  minHeight: "100vh",
  display: "flex",
  alignItems: "center",
  justifyContent: "center",
  background: "linear-gradient(135deg, #1A1A2E 0%, #2D2B55 50%, #6C5CE7 100%)",
};

const cardStyle: React.CSSProperties = {
  width: 420,
  borderRadius: 12,
  boxShadow: "0 8px 24px rgba(0, 0, 0, 0.25)",
};
