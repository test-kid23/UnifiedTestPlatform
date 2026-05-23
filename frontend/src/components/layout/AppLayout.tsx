import { Layout, Menu, Typography } from "antd";
import {
  ProjectOutlined,
  DashboardOutlined,
  ExperimentOutlined,
  VideoCameraOutlined,
} from "@ant-design/icons";
import { useNavigate, Outlet, useLocation, Link } from "react-router-dom";
import { useAuthStore } from "../../stores/useAuthStore";

const { Header, Sider, Content } = Layout;
const { Text } = Typography;

export default function AppLayout() {
  const navigate = useNavigate();
  const location = useLocation();
  const { user, logout } = useAuthStore();

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  // Determine selected menu key based on pathname pattern
  // Supports both flat paths (/cases) and namespaced paths (/:ns/cases)
  const getSelectedKey = (): string => {
    const path = location.pathname;
    if (path.match(/^\/\d+\/cases/)) return "/cases";
    if (path.match(/^\/\d+\/record/)) return "/record";
    if (path === "/dashboard") return "/dashboard";
    if (path === "/projects" || path === "/" || path.match(/^\/\d+/)) return "/projects";
    return path;
  };

  const menuItems = [
    {
      key: "/projects",
      icon: <ProjectOutlined />,
      label: "Projects",
    },
    {
      key: "/dashboard",
      icon: <DashboardOutlined />,
      label: "Dashboard",
    },
    {
      key: "/cases",
      icon: <ExperimentOutlined />,
      label: "Test Cases",
    },
    {
      key: "/record",
      icon: <VideoCameraOutlined />,
      label: "录制",
    },
  ];

  const handleMenuClick = (key: string) => {
    // If the route requires a namespace prefix and we can extract one from the current path
    const namespaceMatch = location.pathname.match(/^\/(\d+)\//);
    const namespace = namespaceMatch ? namespaceMatch[1] : null;

    if (namespace && (key === "/cases" || key === "/record")) {
      navigate(`/${namespace}${key}`);
    } else {
      navigate(key);
    }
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
          <Text
            strong
            style={{ color: "#fff", fontSize: 16, letterSpacing: 1 }}
          >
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
          }}
        >
          <Text style={{ marginRight: 16 }}>Welcome, {user?.username}</Text>
          <Link to="/login" onClick={handleLogout}>
            Logout
          </Link>
        </Header>
        <Content style={{ margin: 24, padding: 24, background: "#fff", borderRadius: 8, minHeight: 280 }}>
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  );
}
