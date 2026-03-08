type TableShellProps = {
    title: string;
    children: React.ReactNode;
};

export function TableShell({
    title,
    children,
}: TableShellProps): React.JSX.Element {
    return (
        <section className="rounded-[var(--radius-card)] border border-[var(--color-line)] bg-[var(--color-panel)] p-4 shadow-[var(--shadow-card)]">
            <h3 className="mb-3 text-sm font-semibold uppercase tracking-[0.14em] text-[var(--color-ink-muted)]">
                {title}
            </h3>
            <div className="overflow-auto">{children}</div>
        </section>
    );
}
