import { createBrowserRouter, Navigate } from "react-router-dom";
import ProtectedRoute from "./ProtectedRoute";
import AppLayout from "../components/layout/AppLayout";

export const router = createBrowserRouter([
  {
    path: "/login",
    lazy: async () => {
      const { default: Login } = await import("../pages/Login");
      return { Component: Login };
    },
  },
  {
    path: "/",
    element: (
      <ProtectedRoute>
        <AppLayout />
      </ProtectedRoute>
    ),
    children: [
      {
        index: true,
        element: <Navigate to="/projects" replace />,
      },
      {
        path: "projects",
        element: <div>项目管理页面 (P2)</div>,
      },
      {
        path: "dashboard",
        element: <div>仪表盘页面 (P2)</div>,
      },
      {
        path: "cases",
        lazy: async () => {
          const { default: CaseList } = await import("../pages/CaseList");
          return { Component: CaseList };
        },
      },
      {
        path: "cases/new",
        lazy: async () => {
          const { default: CaseEditor } = await import("../pages/CaseEditor");
          return { Component: CaseEditor };
        },
      },
      {
        path: "cases/:id",
        lazy: async () => {
          const { default: CaseEditor } = await import("../pages/CaseEditor");
          return { Component: CaseEditor };
        },
      },
      {
        path: "record",
        lazy: async () => {
          const { default: RecordPage } = await import("../pages/RecordPage");
          return { Component: RecordPage };
        },
      },
    ],
  },
  {
    path: "*",
    element: <Navigate to="/login" replace />,
  },
]);
