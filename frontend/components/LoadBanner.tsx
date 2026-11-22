export function LoadBanner({ onRetry }: { onRetry: () => void }) {
  return (
    <div className="flex items-center gap-3 border-b border-line bg-panel px-4 py-1">
      <span className="text-sm text-down">Could not load your portfolio.</span>
      <button
        onClick={onRetry}
        className="min-h-11 border border-line px-2 text-xs hover:bg-white/5 focus-visible:outline-2 focus-visible:outline-primary lg:min-h-0"
      >
        Retry
      </button>
    </div>
  );
}
