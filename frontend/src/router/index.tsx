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
    ],
  },
  {
    path: "*",
    element: <Navigate to="/login" replace />,
  },
]);
