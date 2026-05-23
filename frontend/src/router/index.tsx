import { createBrowserRouter, Navigate } from "react-router-dom";
import ProtectedRoute from "./ProtectedRoute";

export const router = createBrowserRouter([
  {
    path: "/login",
    lazy: async () => {
      const { default: Login } = await import("../pages/Login");
      return { Component: Login };
    },
  },
  {
    path: "/projects",
    element: (
      <ProtectedRoute>
        <div style={{ padding: 24 }}>Projects Page (P2)</div>
      </ProtectedRoute>
    ),
  },
  {
    path: "*",
    element: <Navigate to="/login" replace />,
  },
]);
