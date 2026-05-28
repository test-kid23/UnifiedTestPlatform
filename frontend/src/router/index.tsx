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
        lazy: async () => {
          const { default: Projects } = await import("../pages/Projects");
          return { Component: Projects };
        },
      },
      {
        path: ":ns/cases",
        lazy: async () => {
          const { default: CaseList } = await import("../pages/CaseList");
          return { Component: CaseList };
        },
      },
      {
        path: ":ns/cases/new",
        lazy: async () => {
          const { default: CaseEditor } = await import("../pages/CaseEditor");
          return { Component: CaseEditor };
        },
      },
      {
        path: ":ns/cases/:id",
        lazy: async () => {
          const { default: CaseEditor } = await import("../pages/CaseEditor");
          return { Component: CaseEditor };
        },
      },
      {
        path: ":ns/record",
        lazy: async () => {
          const { default: RecordPage } = await import("../pages/RecordPage");
          return { Component: RecordPage };
        },
      },
      {
        path: ":ns/env-vars",
        lazy: async () => {
          const { default: EnvVars } = await import("../pages/EnvVars");
          return { Component: EnvVars };
        },
      },
      {
        path: ":ns/plans",
        lazy: async () => {
          const { default: PlanList } = await import("../pages/PlanList");
          return { Component: PlanList };
        },
      },
      {
        path: ":ns/executions",
        lazy: async () => {
          const { default: ExecutionList } = await import("../pages/ExecutionList");
          return { Component: ExecutionList };
        },
      },
      {
        path: ":ns/executions/:id",
        lazy: async () => {
          const { default: ExecutionDetail } = await import("../pages/ExecutionDetail");
          return { Component: ExecutionDetail };
        },
      },
      {
        path: ":ns/reports/:id",
        lazy: async () => {
          const { default: ReportPreview } = await import("../pages/ReportPreview");
          return { Component: ReportPreview };
        },
      },
      {
        path: ":ns/dashboard",
        lazy: async () => {
          const { default: Dashboard } = await import("../pages/Dashboard");
          return { Component: Dashboard };
        },
      },
      {
        path: ":ns/data-files",
        lazy: async () => {
          const { default: DataFiles } = await import("../pages/DataFiles");
          return { Component: DataFiles };
        },
      },
      {
        path: ":ns/audit-logs",
        lazy: async () => {
          const { default: AuditLog } = await import("../pages/AuditLog");
          return { Component: AuditLog };
        },
      },
      {
        path: "admin/users",
        lazy: async () => {
          const { default: AdminUsers } = await import("../pages/AdminUsers");
          return { Component: AdminUsers };
        },
      },
    ],
  },
  {
    path: "*",
    element: <Navigate to="/login" replace />,
  },
]);
