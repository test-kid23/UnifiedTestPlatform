import { ConfigProvider } from "antd";
import zhCN from "antd/locale/zh_CN";
import { BrowserRouter } from "react-router-dom";
import { themeConfig } from "./styles/theme";

function App() {
  return (
    <ConfigProvider theme={themeConfig} locale={zhCN}>
      <BrowserRouter>
        <div style={{ padding: 24 }}>
          <h1>Unified Test Platform</h1>
          <p>P0 MVP — Frontend Skeleton</p>
        </div>
      </BrowserRouter>
    </ConfigProvider>
  );
}

export default App;
