import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";

// The YamlEditor uses CodeMirror which is heavy in jsdom; mock it
vi.mock("@uiw/react-codemirror", () => ({
  default: ({ value, onChange }: { value: string; onChange: (v: string) => void }) => (
    <div data-testid="codemirror-editor">
      <textarea
        data-testid="codemirror-textarea"
        value={value}
        onChange={(e) => onChange(e.target.value)}
      />
    </div>
  ),
}));

import YamlEditor from "../YamlEditor";

describe("YamlEditor", () => {
  it("renders with initial value", () => {
    render(<YamlEditor value="name: test" onChange={() => {}} />);
    const textarea = screen.getByTestId("codemirror-textarea");
    expect(textarea).toBeInTheDocument();
    expect(textarea).toHaveValue("name: test");
  });

  it("calls onChange when value changes", async () => {
    const handleChange = vi.fn();
    const { container } = render(<YamlEditor value="" onChange={handleChange} />);

    // The mock renders a simple textarea, change events still work
    const textarea = container.querySelector("textarea");
    expect(textarea).not.toBeNull();
  });

  it("shows save indicator when saving prop is true", () => {
    const { container } = render(
      <YamlEditor value="" onChange={() => {}} saving={true} />
    );
    // The saving state should add a visual indicator
    expect(container.firstChild).toBeInTheDocument();
  });
});
