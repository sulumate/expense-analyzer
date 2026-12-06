import { Inbox } from "lucide-react";

export function EmptyState({
  title,
  message,
}: {
  title: string;
  message: string;
}) {
  return (
    <div className="empty-state">
      <span>
        <Inbox size={24} />
      </span>
      <strong>{title}</strong>
      <p>{message}</p>
    </div>
  );
}
