import { App as AntApp } from "antd";
import { RouterProvider } from "react-router-dom";
import { themeConfig } from "./styles/theme";
import { router } from "./router";
import { LocaleProvider } from "./i18n/LocaleProvider";
import { ErrorBoundary } from "./components/common/ErrorBoundary";

function App() {
  return (
    <LocaleProvider>
      <AntApp>
        <ErrorBoundary>
          <RouterProvider router={router} />
        </ErrorBoundary>
      </AntApp>
    </LocaleProvider>
  );
}

export default App;
