type SectionHeaderProps = {
    title: string;
    subtitle: string;
    action?: React.ReactNode;
};

export function SectionHeader({
    title,
    subtitle,
    action,
}: SectionHeaderProps): React.JSX.Element {
    return (
        <header className="flex flex-col gap-4 border-b border-[var(--glass-border)] pb-5 md:flex-row md:items-end md:justify-between">
            <div className="space-y-1.5">
                <h2 className="font-[var(--font-display)] text-[1.75rem] font-semibold leading-tight tracking-tight text-[var(--color-ink)]">
                    {title}
                </h2>
                <p className="text-sm text-[var(--color-ink-muted)]">
                    {subtitle}
                </p>
            </div>
            {action ? <div className="shrink-0">{action}</div> : null}
        </header>
    );
}
