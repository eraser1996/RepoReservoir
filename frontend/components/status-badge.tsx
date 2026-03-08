type StatusBadgeProps = {
    online: boolean;
    compact?: boolean;
};

export function StatusBadge({ online, compact = false }: StatusBadgeProps): React.JSX.Element {
    if (compact) {
        return (
            <span
                title={online ? "Backend Online" : "Backend Offline"}
                className={`relative flex h-6 w-6 items-center justify-center rounded-full ${
                    online
                        ? "bg-[var(--color-status-success-bg)]"
                        : "bg-[var(--color-status-danger-bg)]"
                }`}>
                <span
                    className={`h-2.5 w-2.5 rounded-full ${
                        online
                            ? "bg-[var(--color-status-success-dot)] animate-status-pulse"
                            : "bg-[var(--color-status-danger-dot)]"
                    }`}
                />
            </span>
        );
    }

    return (
        <span
            className={`inline-flex items-center gap-2 rounded-full px-3 py-1.5 text-xs font-semibold uppercase tracking-[0.1em] ${
                online
                    ? "bg-[var(--color-status-success-bg)] text-[var(--color-status-success-ink)]"
                    : "bg-[var(--color-status-danger-bg)] text-[var(--color-status-danger-ink)]"
            }`}>
            <span
                className={`h-1.5 w-1.5 rounded-full ${
                    online
                        ? "bg-[var(--color-status-success-dot)] animate-status-pulse"
                        : "bg-[var(--color-status-danger-dot)]"
                }`}
            />
            {online ? "Backend Online" : "Backend Offline"}
        </span>
    );
}
