type StatePanelProps = {
    title: string;
    message: string;
    tone?: "info" | "error";
    actionLabel?: string;
    onAction?: () => void;
    details?: string[];
};

export function StatePanel({
    title,
    message,
    tone = "info",
    actionLabel,
    onAction,
    details,
}: StatePanelProps): React.JSX.Element {
    const toneClass =
        tone === "error"
            ? "border-rose-200 bg-rose-50 text-rose-800"
            : "border-sky-200 bg-sky-50 text-sky-900";

    return (
        <section
            className={`rounded-[var(--radius-card)] border p-4 ${toneClass}`}>
            <h3 className="font-semibold">{title}</h3>
            <p className="mt-1 text-sm">{message}</p>
            {details && details.length > 0 ? (
                <ul className="mt-2 space-y-1 text-xs opacity-90">
                    {details.map((detail) => (
                        <li key={detail}>{detail}</li>
                    ))}
                </ul>
            ) : null}
            {actionLabel && onAction ? (
                <button
                    type="button"
                    onClick={onAction}
                    className="mt-3 rounded-md border border-current px-3 py-1 text-xs font-semibold">
                    {actionLabel}
                </button>
            ) : null}
        </section>
    );
}
