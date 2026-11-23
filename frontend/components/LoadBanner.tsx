export function LoadBanner({
  onRetry,
  message = "Could not load your portfolio.",
}: {
  onRetry: () => void;
  message?: string;
}) {
  return (
    <div role="alert" className="flex items-center gap-3 border-b border-line bg-panel px-4 py-1">
      <span className="text-sm text-down">{message}</span>
      <button
        type="button"
        onClick={onRetry}
        className="min-h-11 border border-line px-2 text-xs hover:bg-white/5 focus-visible:outline-2 focus-visible:outline-primary lg:min-h-0"
      >
        Retry
      </button>
    </div>
  );
}
