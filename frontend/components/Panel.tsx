export function Panel({
  title,
  children,
  className = "",
}: {
  title: string;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <section className={`flex min-h-0 flex-col border border-line bg-panel ${className}`}>
      <h2 className="border-b border-line px-4 py-1 text-xs font-semibold uppercase tracking-wider text-muted">
        {title}
      </h2>
      <div className="min-h-0 flex-1 overflow-auto">{children}</div>
    </section>
  );
}
