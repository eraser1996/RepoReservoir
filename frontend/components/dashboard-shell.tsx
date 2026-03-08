"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { StatusBadge } from "@/components/status-badge";
import { getBackendDocsUrl } from "@/lib/env";
import type { HealthResponse } from "@/types/dashboard";

type DashboardShellProps = {
    children: React.ReactNode;
    backendOnline: boolean;
    health: HealthResponse | null;
    healthError: string | null;
};

const navItems = [
    { href: "/", label: "Org Overview" },
    { href: "/duplicate-clusters", label: "Duplicate Explorer" },
    { href: "/capability-view", label: "Capability View" },
    { href: "/admin", label: "Admin" },
];

export function DashboardShell({
    children,
    backendOnline,
    health,
    healthError,
}: DashboardShellProps): React.JSX.Element {
    const pathname = usePathname();

    return (
        <div className="min-h-screen bg-[var(--color-canvas)]">
            <div className="mx-auto grid w-full max-w-[1400px] grid-cols-1 gap-4 px-4 py-4 md:grid-cols-[280px_1fr] md:px-6">
                <aside className="rounded-[var(--radius-panel)] border border-[var(--color-line)] bg-[var(--color-panel)] p-4 shadow-[var(--shadow-card)]">
                    <p className="text-xs uppercase tracking-[0.22em] text-[var(--color-ink-muted)]">
                        ReservoirAI
                    </p>
                    <h1 className="mt-2 text-2xl font-semibold text-[var(--color-ink)]">
                        Code Signal Dashboard
                    </h1>
                    <p className="mt-2 text-sm text-[var(--color-ink-muted)]">
                        Executive summary plus technical drill-down for
                        cross-repo quality signals.
                    </p>
                    <div className="mt-4">
                        <StatusBadge online={backendOnline} />
                    </div>
                    <div className="mt-3 rounded-md border border-[var(--color-line)] bg-[var(--color-panel-soft)] p-3 text-xs text-[var(--color-ink-muted)]">
                        {healthError ? (
                            <p>Health check failed: {healthError}</p>
                        ) : null}
                        {!healthError && health ? (
                            <div className="space-y-1">
                                <p>
                                    DB configured:{" "}
                                    {health.database_configured ? "yes" : "no"}
                                </p>
                                <p>
                                    DB reachable:{" "}
                                    {health.database_reachable ? "yes" : "no"}
                                </p>
                                <p>
                                    Webhook secret:{" "}
                                    {health.webhook_secret_configured
                                        ? "yes"
                                        : "no"}
                                </p>
                            </div>
                        ) : null}
                        {!healthError && !health ? (
                            <p>Checking backend health...</p>
                        ) : null}
                    </div>
                    <nav className="mt-6 space-y-1">
                        {navItems.map((item) => {
                            const active = pathname === item.href;
                            return (
                                <Link
                                    key={item.href}
                                    href={item.href}
                                    className={`block rounded-md px-3 py-2 text-sm font-medium ${
                                        active
                                            ? "bg-[var(--color-accent)] text-[var(--color-ink-inverse)]"
                                            : "text-[var(--color-ink)] hover:bg-[var(--color-panel-soft)]"
                                    }`}>
                                    {item.label}
                                </Link>
                            );
                        })}
                    </nav>
                    <a
                        href={`${getBackendDocsUrl()}/docs`}
                        target="_blank"
                        rel="noreferrer"
                        className="mt-6 inline-block text-sm font-semibold text-[var(--color-accent-ink)] underline underline-offset-2">
                        API docs (Swagger)
                    </a>
                </aside>
                <main className="space-y-4">{children}</main>
            </div>
        </div>
    );
}
