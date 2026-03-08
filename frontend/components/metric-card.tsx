type MetricCardProps = {
    label: string;
    value: string | number;
    tone?: "default" | "highlight";
};

export function MetricCard({
    label,
    value,
    tone = "default",
}: MetricCardProps): React.JSX.Element {
    const toneClass =
        tone === "highlight"
            ? "bg-[var(--color-panel-strong)] text-[var(--color-ink-inverse)]"
            : "bg-[var(--color-panel)] text-[var(--color-ink)]";

    return (
        <article
            className={`rounded-[var(--radius-card)] border border-[var(--color-line)] p-4 shadow-[var(--shadow-card)] ${toneClass}`}>
            <p className="text-xs uppercase tracking-[0.16em] text-[var(--color-ink-muted)]">
                {label}
            </p>
            <p className="mt-2 text-3xl font-semibold">{value}</p>
        </article>
    );
}
