import { fireEvent, render, screen } from "@testing-library/react";

import { MonthPicker } from "./MonthPicker";

describe("MonthPicker", () => {
  it("moves to the previous month across a year boundary", () => {
    const onChange = vi.fn();
    render(<MonthPicker month="2026-01-01" onChange={onChange} />);

    fireEvent.click(screen.getByRole("button", { name: "Previous month" }));

    expect(onChange).toHaveBeenCalledWith("2025-12-01");
  });

  it("shows a human-readable month", () => {
    render(<MonthPicker month="2026-12-01" onChange={() => undefined} />);
    expect(screen.getByText("December 2026")).toBeInTheDocument();
  });
});
