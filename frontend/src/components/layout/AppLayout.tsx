import { Layout, Menu, Typography } from "antd";
import {
  ProjectOutlined,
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

  // Extract namespace (project ID) from URL: /:ns/...
  const namespace = location.pathname.match(/^\/(\d+)\//)?.[1] || null;

  const getSelectedKey = (): string => {
    const path = location.pathname;
    if (namespace) {
      if (path.includes("/cases")) return "/cases";
      if (path.includes("/record")) return "/record";
    }
    if (path === "/projects" || path === "/") return "/projects";
    return "/projects";
  };

  const menuItems = [
    {
      key: "/projects",
      icon: <ProjectOutlined />,
      label: "项目",
    },
    {
      key: "/cases",
      icon: <ExperimentOutlined />,
      label: "用例管理",
    },
    {
      key: "/record",
      icon: <VideoCameraOutlined />,
      label: "录制",
    },
  ];

  const handleMenuClick = (key: string) => {
    if (key === "/projects") {
      navigate("/projects");
    } else if (namespace) {
      navigate(`/${namespace}${key}`);
    }
    // If no namespace selected, do nothing — user needs to select a project first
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
          }}
        >
          <Text style={{ marginRight: 16 }}>
            欢迎, {user?.username}
            {namespace && (
              <Text type="secondary" style={{ marginLeft: 8 }}>
                | 当前项目: #{namespace}
              </Text>
            )}
          </Text>
          <Link to="/login" onClick={handleLogout}>
            退出登录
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
