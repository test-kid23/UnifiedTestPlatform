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
      message.success("Login successful");
      navigate("/projects", { replace: true });
    } catch {
      message.error("Login failed, please check your credentials");
    }
  };

  const handleRegister = async (values: {
    username: string;
    email: string;
    password: string;
  }) => {
    try {
      await register(values.username, values.email, values.password);
      message.success("Registration successful");
      navigate("/projects", { replace: true });
    } catch {
      message.error("Registration failed, please try again");
    }
  };

  const tabItems = [
    {
      key: "login",
      label: "Login",
      children: (
        <Form
          form={loginForm}
          onFinish={handleLogin}
          layout="vertical"
          size="large"
        >
          <Form.Item
            name="username"
            rules={[{ required: true, message: "Please enter your username" }]}
          >
            <Input prefix={<UserOutlined />} placeholder="Username" />
          </Form.Item>
          <Form.Item
            name="password"
            rules={[{ required: true, message: "Please enter your password" }]}
          >
            <Input.Password prefix={<LockOutlined />} placeholder="Password" />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" loading={loading} block>
              Login
            </Button>
          </Form.Item>
        </Form>
      ),
    },
    {
      key: "register",
      label: "Register",
      children: (
        <Form
          form={registerForm}
          onFinish={handleRegister}
          layout="vertical"
          size="large"
        >
          <Form.Item
            name="username"
            rules={[{ required: true, message: "Please enter a username" }]}
          >
            <Input prefix={<UserOutlined />} placeholder="Username" />
          </Form.Item>
          <Form.Item
            name="email"
            rules={[
              { required: true, message: "Please enter your email" },
              { type: "email", message: "Please enter a valid email" },
            ]}
          >
            <Input prefix={<MailOutlined />} placeholder="Email" />
          </Form.Item>
          <Form.Item
            name="password"
            rules={[{ required: true, min: 6, message: "Password must be at least 6 characters" }]}
          >
            <Input.Password prefix={<LockOutlined />} placeholder="Password" />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" loading={loading} block>
              Register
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
          Unified Test Platform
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
