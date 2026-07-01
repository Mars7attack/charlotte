import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { JsonPanel } from "@/components/json-panel";

describe("JsonPanel", () => {
  it("renders the title and payload", () => {
    render(<JsonPanel title="Payload JSON" value={{ hello: "world" }} defaultOpen />);

    expect(screen.getByText("Payload JSON")).toBeInTheDocument();
    expect(screen.getByText(/hello/)).toBeInTheDocument();
  });
});
