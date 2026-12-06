import { ChartNoAxesCombined } from "lucide-react";

export function Logo({ compact = false }: { compact?: boolean }) {
  return (
    <div className="brand" aria-label="TengeWise">
      <span className="brand__mark">
        <ChartNoAxesCombined size={21} strokeWidth={2.4} />
      </span>
      {!compact && (
        <span className="brand__word">
          Tenge<span>Wise</span>
        </span>
      )}
    </div>
  );
}
