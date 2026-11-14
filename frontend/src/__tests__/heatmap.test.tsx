import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { Treemap } from "recharts";
import { Cell } from "@/components/Heatmap";

describe("Heatmap cell", () => {
  it("renders a treemap with one position without crashing", () => {
    const data = [{ name: "AAPL", size: 1900, pct: 2.5 }];
    const { container } = render(
      <Treemap width={400} height={200} data={data} dataKey="size" isAnimationActive={false} content={<Cell />} />,
    );
    expect(container.querySelector('[data-testid="heatmap-cell-AAPL"]')).not.toBeNull();
  });
});
