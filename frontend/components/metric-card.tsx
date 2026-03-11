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
            className={`group relative overflow-hidden rounded-[var(--radius-card)] transition-all duration-[var(--motion-base)] ease-[var(--motion-standard)] hover:-translate-y-1.5 ${
                isHighlight
                    ? "border border-[var(--color-accent)]/40 bg-[color-mix(in_srgb,var(--color-accent)_88%,transparent)] text-[var(--color-ink-inverse)] shadow-[var(--glass-shadow-hover),0_0_24px_var(--color-accent-glow)] backdrop-blur-[var(--glass-blur)] [box-shadow:var(--glass-shadow-hover),0_0_28px_var(--color-accent-glow),var(--glass-accent-inset)]"
                    : "glass hover:shadow-[var(--glass-shadow-hover)]"
            }`}>
            {/* Specular top-left highlight */}
            <span
                aria-hidden="true"
                className="pointer-events-none absolute inset-0 bg-gradient-to-br from-white/25 via-white/5 to-transparent opacity-75"
            />
            {/* Hover glow orb */}
            <span
                aria-hidden="true"
                className={`pointer-events-none absolute -top-6 -right-6 h-20 w-20 rounded-full blur-2xl transition-opacity duration-[var(--motion-base)] group-hover:opacity-100 opacity-0 ${
                    isHighlight
                        ? "bg-white/20"
                        : "bg-[var(--color-accent)] opacity-0 group-hover:opacity-15"
                }`}
            />
            <div className="relative p-5">
                <p
                    className={`text-[10px] font-semibold uppercase tracking-[0.2em] ${
                        isHighlight
                            ? "text-white/70"
                            : "text-[var(--color-ink-muted)]"
                    }`}>
                    {label}
                </p>
                <p
                    className={`mt-2.5 font-[var(--font-display)] text-[2.25rem] font-semibold leading-none tracking-tight ${
                        isHighlight ? "text-white" : "text-[var(--color-ink)]"
                    }`}>
                    {value}
                </p>
            </div>
        </article>
    );
}
