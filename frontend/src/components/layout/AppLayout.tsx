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

  const getSelectedKey = (): string => {
    const path = location.pathname;
    if (path.startsWith("/cases")) return "/cases";
    if (path.startsWith("/record")) return "/record";
    if (path === "/dashboard") return "/dashboard";
    return "/projects";
  };

  const menuItems = [
    {
      key: "/projects",
      icon: <ProjectOutlined />,
      label: "项目",
    },
    {
      key: "/dashboard",
      icon: <DashboardOutlined />,
      label: "仪表盘",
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
          onClick={({ key }) => navigate(key)}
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
          <Text style={{ marginRight: 16 }}>欢迎, {user?.username}</Text>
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
