type TableShellProps = {
    title: string;
    children: React.ReactNode;
    caption?: string;
};

export function TableShell({
    title,
    children,
    caption,
}: TableShellProps): React.JSX.Element {
    return (
        <section className="glass rounded-[var(--radius-card)] overflow-hidden">
            <div className="flex items-center justify-between border-b border-[var(--glass-border)] px-4 py-3">
                <h3 className="text-[11px] font-semibold uppercase tracking-[0.18em] text-[var(--color-ink-muted)]">
                    {title}
                </h3>
                {caption ? (
                    <span className="text-[11px] text-[var(--color-ink-muted)]">
                        {caption}
                    </span>
                ) : null}
            </div>
            <div className="overflow-auto p-4">{children}</div>
        </section>
    );
}
