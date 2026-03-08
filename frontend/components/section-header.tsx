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
        <header className="flex flex-wrap items-end justify-between gap-3">
            <div>
                <h2 className="text-xl font-semibold text-[var(--color-ink)]">
                    {title}
                </h2>
                <p className="text-sm text-[var(--color-ink-muted)]">
                    {subtitle}
                </p>
            </div>
            {action}
        </header>
    );
}
