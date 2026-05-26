import { App as AntApp } from "antd";
import { RouterProvider } from "react-router-dom";
import { themeConfig } from "./styles/theme";
import { router } from "./router";
import { LocaleProvider } from "./i18n/LocaleProvider";

function App() {
  return (
    <LocaleProvider>
      <AntApp>
        <RouterProvider router={router} />
      </AntApp>
    </LocaleProvider>
  );
}

export default App;
