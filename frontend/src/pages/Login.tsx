import { useState, useEffect } from "react";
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
import { useIntl, FormattedMessage } from "react-intl";
import { useAuthStore } from "../stores/useAuthStore";

const { Title } = Typography;

type TabKey = "login" | "register";

export default function Login() {
  const [activeTab, setActiveTab] = useState<TabKey>("login");
  const [loginForm] = Form.useForm();
  const [registerForm] = Form.useForm();
  const { message } = App.useApp();
  const navigate = useNavigate();
  const { login, register, loading, isAuthenticated } = useAuthStore();
  const intl = useIntl();

  useEffect(() => {
    if (isAuthenticated) {
      navigate("/projects", { replace: true });
    }
  }, [isAuthenticated, navigate]);

  if (isAuthenticated) {
    return null;
  }

  const handleLogin = async (values: { username: string; password: string }) => {
    try {
      await login(values.username, values.password);
      message.success(intl.formatMessage({ id: "login.success" }));
      navigate("/projects", { replace: true });
    } catch {
      message.error(intl.formatMessage({ id: "login.failed" }));
    }
  };

  const handleRegister = async (values: {
    username: string;
    email: string;
    password: string;
  }) => {
    try {
      await register(values.username, values.email, values.password);
      message.success(intl.formatMessage({ id: "login.registerSuccess" }));
      navigate("/projects", { replace: true });
    } catch {
      message.error(intl.formatMessage({ id: "login.failed" }));
    }
  };

  const tabItems = [
    {
      key: "login",
      label: intl.formatMessage({ id: "login.title" }),
      children: (
        <Form
          form={loginForm}
          onFinish={handleLogin}
          layout="vertical"
          size="large"
        >
          <Form.Item
            name="username"
            rules={[{ required: true, message: intl.formatMessage({ id: "login.usernamePlaceholder" }) }]}
          >
            <Input prefix={<UserOutlined />} placeholder={intl.formatMessage({ id: "login.username" })} />
          </Form.Item>
          <Form.Item
            name="password"
            rules={[{ required: true, message: intl.formatMessage({ id: "login.passwordPlaceholder" }) }]}
          >
            <Input.Password prefix={<LockOutlined />} placeholder={intl.formatMessage({ id: "login.password" })} />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" loading={loading} block>
              <FormattedMessage id="login.submit" />
            </Button>
          </Form.Item>
        </Form>
      ),
    },
    {
      key: "register",
      label: intl.formatMessage({ id: "login.register" }),
      children: (
        <Form
          form={registerForm}
          onFinish={handleRegister}
          layout="vertical"
          size="large"
        >
          <Form.Item
            name="username"
            rules={[{ required: true, message: intl.formatMessage({ id: "login.usernamePlaceholder" }) }]}
          >
            <Input prefix={<UserOutlined />} placeholder={intl.formatMessage({ id: "login.username" })} />
          </Form.Item>
          <Form.Item
            name="email"
            rules={[
              { required: true, message: intl.formatMessage({ id: "login.emailPlaceholder" }) },
              { type: "email", message: intl.formatMessage({ id: "login.emailPlaceholder" }) },
            ]}
          >
            <Input prefix={<MailOutlined />} placeholder={intl.formatMessage({ id: "login.email" })} />
          </Form.Item>
          <Form.Item
            name="password"
            rules={[{ required: true, min: 6, message: intl.formatMessage({ id: "login.passwordPlaceholder" }) }]}
          >
            <Input.Password prefix={<LockOutlined />} placeholder={intl.formatMessage({ id: "login.password" })} />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" loading={loading} block>
              <FormattedMessage id="login.registerSubmit" />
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
          <FormattedMessage id="app.title" />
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
