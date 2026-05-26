import { Layout, Menu, Typography, App, Button, Dropdown } from "antd";
import {
  ProjectOutlined,
  ExperimentOutlined,
  VideoCameraOutlined,
  KeyOutlined,
  ThunderboltOutlined,
  HistoryOutlined,
  DashboardOutlined,
  FileTextOutlined,
  AuditOutlined,
  GlobalOutlined,
  UserOutlined,
} from "@ant-design/icons";
import { useNavigate, Outlet, useLocation, Link } from "react-router-dom";
import { FormattedMessage, useIntl } from "react-intl";
import { useAuthStore } from "../../stores/useAuthStore";
import { useLocale } from "../../i18n/LocaleProvider";
import type { Locale } from "../../i18n";

const { Header, Sider, Content } = Layout;
const { Text } = Typography;

export default function AppLayout() {
  const navigate = useNavigate();
  const location = useLocation();
  const { user, logout } = useAuthStore();
  const { message } = App.useApp();
  const intl = useIntl();
  const { locale, setLocale } = useLocale();

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  const namespace = location.pathname.match(/^\/(\d+)\//)?.[1] || null;

  const getSelectedKey = (): string => {
    const path = location.pathname;
    if (namespace) {
      if (path.includes("/cases")) return "/cases";
      if (path.includes("/record")) return "/record";
      if (path.includes("/audit-logs")) return "/audit-logs";
    }
    if (path.includes("/admin/users")) return "/admin/users";
    return "/projects";
  };

  const menuItems = [
    {
      key: "/projects",
      icon: <ProjectOutlined />,
      label: <FormattedMessage id="nav.projects" />,
    },
    {
      key: "/cases",
      icon: <ExperimentOutlined />,
      label: <FormattedMessage id="nav.cases" />,
    },
    {
      key: "/record",
      icon: <VideoCameraOutlined />,
      label: <FormattedMessage id="nav.record" />,
    },
    {
      key: "/env-vars",
      icon: <KeyOutlined />,
      label: <FormattedMessage id="nav.envVars" />,
    },
    {
      key: "/plans",
      icon: <ThunderboltOutlined />,
      label: <FormattedMessage id="nav.plans" />,
    },
    {
      key: "/executions",
      icon: <HistoryOutlined />,
      label: <FormattedMessage id="nav.executions" />,
    },
    {
      key: "/dashboard",
      icon: <DashboardOutlined />,
      label: <FormattedMessage id="nav.dashboard" />,
    },
    {
      key: "/data-files",
      icon: <FileTextOutlined />,
      label: <FormattedMessage id="nav.dataFiles" />,
    },
    {
      key: "/audit-logs",
      icon: <AuditOutlined />,
      label: <FormattedMessage id="nav.auditLogs" />,
    },
    ...(user?.role === "admin"
      ? [
          {
            key: "/admin/users",
            icon: <UserOutlined />,
            label: <FormattedMessage id="nav.adminUsers" />,
          },
        ]
      : []),
  ];

  const handleMenuClick = (key: string) => {
    if (key === "/projects") {
      navigate("/projects");
    } else if (key.startsWith("/admin")) {
      navigate(key);
    } else if (namespace) {
      navigate(`/${namespace}${key}`);
    } else {
      message.info(intl.formatMessage({ id: "app.selectProject" }));
      navigate("/projects");
    }
  };

  const localeLabels: Record<Locale, string> = { "zh-CN": "中文", "en-US": "English" };

  const localeMenuItems = {
    items: (["zh-CN", "en-US"] as Locale[]).map((l) => ({
      key: l,
      label: localeLabels[l],
      onClick: () => setLocale(l),
    })),
  };

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <Sider
        collapsible
        style={{
          overflow: "auto",
          height: "100vh",
          position: "fixed",
          left: 0,
          top: 0,
          bottom: 0,
        }}
      >
        <div
          style={{
            height: 64,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          <Text strong style={{ color: "#fff", fontSize: 16, letterSpacing: 1 }}>
            UTP
          </Text>
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[getSelectedKey()]}
          items={menuItems}
          onClick={({ key }) => handleMenuClick(key)}
        />
      </Sider>
      <Layout style={{ marginLeft: 200 }}>
        <Header
          style={{
            background: "#fff",
            padding: "0 24px",
            display: "flex",
            justifyContent: "flex-end",
            alignItems: "center",
            borderBottom: "1px solid #f0f0f0",
            gap: 12,
          }}
        >
          <Dropdown menu={localeMenuItems} trigger={["click"]}>
            <Button
              size="small"
              icon={<GlobalOutlined />}
              style={{ border: "none" }}
            >
              {localeLabels[locale]}
            </Button>
          </Dropdown>
          <Text>
            <FormattedMessage
              id="app.welcome"
              values={{ username: user?.username }}
            />
            {namespace && (
              <Text type="secondary" style={{ marginLeft: 8 }}>
                | <FormattedMessage id="app.currentProject" />: #{namespace}
              </Text>
            )}
          </Text>
          <Link to="/login" onClick={handleLogout}>
            <FormattedMessage id="app.logout" />
          </Link>
        </Header>
        <Content
          style={{
            margin: 24,
            padding: 24,
            background: "#fff",
            borderRadius: 8,
            minHeight: 280,
          }}
        >
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  );
}
