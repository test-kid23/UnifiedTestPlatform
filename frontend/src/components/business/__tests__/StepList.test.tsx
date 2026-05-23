import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import StepList from "../StepList";

const sampleSteps = [
  { action: "navigate", selector: "https://example.com", value: null },
  { action: "fill", selector: 'input[name="username"]', value: "admin" },
  { action: "click", selector: "#login-btn", value: null },
];

describe("StepList", () => {
  it("renders empty placeholder when no steps", () => {
    render(<StepList steps={[]} />);
    expect(screen.getByText(/暂无录制步骤/i)).toBeInTheDocument();
  });

  it("renders step list with correct step count", () => {
    render(<StepList steps={sampleSteps} />);
    expect(screen.getByText("navigate")).toBeInTheDocument();
    expect(screen.getByText("fill")).toBeInTheDocument();
    expect(screen.getByText("click")).toBeInTheDocument();
  });

  it("displays selectors for each step", () => {
    render(<StepList steps={sampleSteps} />);
    expect(screen.getByText("https://example.com")).toBeInTheDocument();
    expect(screen.getByText('input[name="username"]')).toBeInTheDocument();
    expect(screen.getByText("#login-btn")).toBeInTheDocument();
  });
});
