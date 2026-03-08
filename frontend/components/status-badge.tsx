type StatusBadgeProps = {
    online: boolean;
};

export function StatusBadge({ online }: StatusBadgeProps): React.JSX.Element {
    return (
        <span
            className={`inline-flex items-center gap-2 rounded-full px-3 py-1 text-xs font-semibold uppercase tracking-[0.12em] ${
                online
                    ? "bg-emerald-500/15 text-emerald-700"
                    : "bg-rose-500/15 text-rose-700"
            }`}>
            <span
                className={`h-2 w-2 rounded-full ${online ? "bg-emerald-500" : "bg-rose-500"}`}
            />
            {online ? "Backend Online" : "Backend Offline"}
        </span>
    );
}
