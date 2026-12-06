import { ChevronLeft, ChevronRight } from "lucide-react";

const formatMonth = (month: string): string =>
  new Intl.DateTimeFormat("en-US", { month: "long", year: "numeric" }).format(
    new Date(`${month}T00:00:00`),
  );

const shiftMonth = (month: string, offset: number): string => {
  const date = new Date(`${month}T00:00:00`);
  date.setMonth(date.getMonth() + offset);
  const year = date.getFullYear();
  const monthNumber = String(date.getMonth() + 1).padStart(2, "0");
  return `${year}-${monthNumber}-01`;
};

export function MonthPicker({
  month,
  onChange,
}: {
  month: string;
  onChange: (value: string) => void;
}) {
  return (
    <div className="month-picker">
      <button
        onClick={() => onChange(shiftMonth(month, -1))}
        aria-label="Previous month"
      >
        <ChevronLeft size={17} />
      </button>
      <span>{formatMonth(month)}</span>
      <button
        onClick={() => onChange(shiftMonth(month, 1))}
        aria-label="Next month"
      >
        <ChevronRight size={17} />
      </button>
    </div>
  );
}
