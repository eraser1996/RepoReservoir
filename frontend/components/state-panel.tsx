import { IconAlertTriangle, IconInfo } from "@/components/icons";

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
    const isError = tone === "error";
    const toneClass = isError
        ? "border-[var(--color-state-error-border)] bg-[var(--color-state-error-bg)] text-[var(--color-state-error-ink)] backdrop-blur-[var(--glass-blur)]"
        : "border-[var(--color-state-info-border)] bg-[var(--color-state-info-bg)] text-[var(--color-state-info-ink)] backdrop-blur-[var(--glass-blur)]";

    return (
        <section
            className={`rounded-[var(--radius-card)] border p-4 ${toneClass}`}
            role={isError ? "alert" : "status"}>
            <div className="flex items-start gap-3">
                <div className="mt-0.5 shrink-0 opacity-80">
                    {isError ? (
                        <IconAlertTriangle size={15} />
                    ) : (
                        <IconInfo size={15} />
                    )}
                </div>
                <div className="min-w-0 flex-1">
                    <h3 className="text-sm font-semibold">{title}</h3>
                    <p className="mt-0.5 text-sm opacity-90">{message}</p>
                    {details && details.length > 0 ? (
                        <ul className="mt-2 space-y-1 text-xs opacity-80">
                            {details.map((detail) => (
                                <li key={detail} className="font-mono">
                                    {detail}
                                </li>
                            ))}
                        </ul>
                    ) : null}
                    {actionLabel && onAction ? (
                        <button
                            type="button"
                            onClick={onAction}
                            className="mt-3 rounded-xl border border-current/30 bg-current/[0.08] px-3 py-1.5 text-xs font-semibold backdrop-blur-sm transition-all duration-[var(--motion-fast)] hover:bg-current/[0.15] active:scale-[0.97]">
                            {actionLabel}
                        </button>
                    ) : null}
                </div>
            </div>
        </section>
    );
}
