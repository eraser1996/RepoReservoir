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
    const isHighlight = tone === "highlight";

    return (
        <article
            className={`group relative overflow-hidden rounded-[var(--radius-card)] border p-5 shadow-[var(--shadow-card)] transition-all duration-[var(--motion-base)] ease-[var(--motion-standard)] hover:-translate-y-px hover:shadow-[var(--shadow-panel)] ${
                isHighlight
                    ? "border-transparent bg-[var(--color-accent)] text-[var(--color-ink-inverse)]"
                    : "border-[var(--color-line)] bg-[var(--color-panel)] text-[var(--color-ink)]"
            }`}>
            {/* Subtle decorative gradient */}
            <span
                aria-hidden="true"
                className={`pointer-events-none absolute inset-0 opacity-0 transition-opacity duration-[var(--motion-base)] group-hover:opacity-100 ${
                    isHighlight
                        ? "bg-[radial-gradient(ellipse_at_top_right,rgba(255,255,255,0.15),transparent_60%)]"
                        : "bg-[radial-gradient(ellipse_at_top_right,color-mix(in_srgb,var(--color-accent)_6%,transparent),transparent_60%)]"
                }`}
            />
            <p
                className={`text-[10px] font-semibold uppercase tracking-[0.2em] ${
                    isHighlight ? "text-[var(--color-ink-inverse)]/75" : "text-[var(--color-ink-muted)]"
                }`}>
                {label}
            </p>
            <p
                className={`mt-2.5 font-[var(--font-display)] text-[2.25rem] font-semibold leading-none tracking-tight ${
                    isHighlight ? "text-[var(--color-ink-inverse)]" : "text-[var(--color-ink)]"
                }`}>
                {value}
            </p>
        </article>
    );
}
