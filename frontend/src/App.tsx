import { useEffect } from "react";
import { App as AntApp } from "antd";
import { RouterProvider } from "react-router-dom";
import { themeConfig } from "./styles/theme";
import { router } from "./router";
import { LocaleProvider } from "./i18n/LocaleProvider";
import { ErrorBoundary } from "./components/common/ErrorBoundary";
import { useAuthStore } from "./stores/useAuthStore";

function App() {
  const checkAuth = useAuthStore((s) => s.checkAuth);

  useEffect(() => {
    checkAuth();
  }, [checkAuth]);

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
