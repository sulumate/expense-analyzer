import { render, screen } from "@testing-library/react";
import { Wallet } from "lucide-react";

import { MetricCard } from "./MetricCard";

it("renders a metric and its trend context", () => {
  render(
    <MetricCard
      label="Total spending"
      value="₸42K"
      detail="vs. previous month"
      icon={Wallet}
      trend={-8.4}
    />,
  );

  expect(screen.getByText("Total spending")).toBeInTheDocument();
  expect(screen.getByText("₸42K")).toBeInTheDocument();
  expect(screen.getByText("8.4%")).toBeInTheDocument();
});
