"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { StatusBadge } from "@/components/status-badge";
import { ThemeToggle } from "@/components/theme-toggle";
import {
    IconAdmin,
    IconCapability,
    IconChevronLeft,
    IconChevronRight,
    IconDatabase,
    IconDuplicate,
    IconExternal,
    IconHome,
    IconMenu,
    IconX,
} from "@/components/icons";
import { getBackendDocsUrl } from "@/lib/env";
import type { HealthResponse } from "@/types/dashboard";

type DashboardShellProps = {
    children: React.ReactNode;
    backendOnline: boolean;
    health: HealthResponse | null;
    healthError: string | null;
};

const navItems = [
    { href: "/", label: "Org Overview", Icon: IconHome },
    {
        href: "/duplicate-clusters",
        label: "Duplicate Explorer",
        Icon: IconDuplicate,
    },
    {
        href: "/capability-view",
        label: "Capability View",
        Icon: IconCapability,
    },
    { href: "/admin", label: "Admin", Icon: IconAdmin },
] as const;

const SIDEBAR_STORAGE_KEY = "rr_sidebar_collapsed_v1";

export function DashboardShell({
    children,
    backendOnline,
    health,
    healthError,
}: DashboardShellProps): React.JSX.Element {
    const pathname = usePathname();
    const [desktopCollapsed, setDesktopCollapsed] = useState(false);
    const [mobileNavOpen, setMobileNavOpen] = useState(false);

    useEffect(() => {
        const stored = localStorage.getItem(SIDEBAR_STORAGE_KEY);
        setDesktopCollapsed(stored === "true");
    }, []);

    useEffect(() => {
        localStorage.setItem(SIDEBAR_STORAGE_KEY, desktopCollapsed.toString());
    }, [desktopCollapsed]);

    useEffect(() => {
        setMobileNavOpen(false);
    }, [pathname]);

    useEffect(() => {
        if (!mobileNavOpen) {
            return;
        }

        const onEsc = (event: KeyboardEvent): void => {
            if (event.key === "Escape") {
                setMobileNavOpen(false);
            }
        };
        window.addEventListener("keydown", onEsc);
        return () => window.removeEventListener("keydown", onEsc);
    }, [mobileNavOpen]);

    const sidebarWidth = desktopCollapsed
        ? "var(--shell-sidebar-collapsed)"
        : "var(--shell-sidebar-expanded)";

    const navBlock = (
        collapsed: boolean,
        mobile = false,
    ): React.JSX.Element => (
        <div className="flex min-h-0 flex-1 flex-col">
            <nav
                className={`mt-5 flex flex-col gap-0.5 ${collapsed && !mobile ? "items-center" : ""}`}
                aria-label="Primary">
                {navItems.map((item) => {
                    const active = pathname === item.href;
                    return (
                        <Link
                            key={item.href}
                            href={item.href}
                            title={
                                collapsed && !mobile ? item.label : undefined
                            }
                            className={`group flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors duration-[var(--motion-fast)] ${
                                collapsed && !mobile
                                    ? "w-10 justify-center px-0"
                                    : ""
                            } ${
                                active
                                    ? "bg-[var(--color-accent)] text-[var(--color-ink-inverse)] shadow-sm"
                                    : "text-[var(--color-ink-muted)] hover:bg-[var(--color-panel-soft)] hover:text-[var(--color-ink)]"
                            }`}>
                            <item.Icon
                                size={16}
                                className={`shrink-0 transition-transform duration-[var(--motion-fast)] ${active ? "" : "group-hover:scale-110"}`}
                            />
                            {!collapsed || mobile ? (
                                <span className="truncate">{item.label}</span>
                            ) : (
                                <span className="sr-only">{item.label}</span>
                            )}
                        </Link>
                    );
                })}
            </nav>

            <div className="mt-auto pt-4">
                <div
                    className={`rounded-lg border border-[var(--color-line)] p-3 text-xs text-[var(--color-ink-muted)] transition-all duration-[var(--motion-base)] ${
                        collapsed && !mobile ? "flex justify-center" : ""
                    }`}>
                    {collapsed && !mobile ? (
                        <IconDatabase size={14} />
                    ) : (
                        <>
                            {healthError ? (
                                <p className="text-[var(--color-state-error-ink)]">
                                    Health check failed
                                </p>
                            ) : health ? (
                                <div className="space-y-1.5">
                                    <p className="flex items-center justify-between gap-2">
                                        <span className="text-[var(--color-ink-muted)]">
                                            DB
                                        </span>
                                        <span
                                            className={`font-medium ${health.database_reachable ? "text-[var(--color-status-success-ink)]" : "text-[var(--color-status-danger-ink)]"}`}>
                                            {health.database_reachable
                                                ? "online"
                                                : "offline"}
                                        </span>
                                    </p>
                                    <p className="flex items-center justify-between gap-2">
                                        <span className="text-[var(--color-ink-muted)]">
                                            Webhook
                                        </span>
                                        <span
                                            className={`font-medium ${health.webhook_secret_configured ? "text-[var(--color-status-success-ink)]" : "text-[var(--color-status-danger-ink)]"}`}>
                                            {health.webhook_secret_configured
                                                ? "set"
                                                : "missing"}
                                        </span>
                                    </p>
                                </div>
                            ) : (
                                <p>Checking health…</p>
                            )}
                        </>
                    )}
                </div>

                <a
                    href={`${getBackendDocsUrl()}/docs`}
                    target="_blank"
                    rel="noreferrer"
                    className={`mt-2 flex items-center gap-2 rounded-lg px-3 py-2 text-xs font-medium text-[var(--color-ink-muted)] transition-colors duration-[var(--motion-fast)] hover:bg-[var(--color-panel-soft)] hover:text-[var(--color-ink)] ${
                        collapsed && !mobile ? "w-10 justify-center px-0" : ""
                    }`}>
                    <IconExternal size={13} className="shrink-0" />
                    {!collapsed || mobile ? (
                        <span>API docs (Swagger)</span>
                    ) : (
                        <span>API</span>
                    )}
                </a>
            </div>
        </div>
    );

    return (
        <div className="min-h-screen bg-[var(--color-canvas)]">
            {/* ── Mobile top bar ── */}
            <header className="sticky top-0 z-30 border-b border-[var(--color-line)] bg-[var(--color-panel)]/90 px-4 py-3 backdrop-blur-md md:hidden">
                <div className="mx-auto flex w-full max-w-[var(--shell-content-max)] items-center justify-between gap-3">
                    <button
                        data-testid="mobile-menu-open"
                        type="button"
                        aria-label="Open navigation menu"
                        onClick={() => setMobileNavOpen(true)}
                        className="flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--color-line)] text-[var(--color-ink)] transition-colors duration-[var(--motion-fast)] hover:bg-[var(--color-panel-soft)]">
                        <IconMenu size={16} />
                    </button>
                    <span className="text-xs font-semibold uppercase tracking-[0.2em] text-[var(--color-ink-muted)]">
                        ReservoirAI
                    </span>
                    <ThemeToggle />
                </div>
            </header>

            {/* ── Mobile overlay ── */}
            {mobileNavOpen ? (
                <div
                    className="fixed inset-0 z-40 bg-black/50 backdrop-blur-sm md:hidden"
                    onClick={() => setMobileNavOpen(false)}
                    aria-hidden="true"
                />
            ) : null}

            {/* ── Mobile drawer ── */}
            <aside
                data-testid="mobile-nav-drawer"
                aria-label="Mobile navigation drawer"
                className={`fixed inset-y-0 left-0 z-50 flex w-[min(86vw,320px)] flex-col border-r border-[var(--color-line)] bg-[var(--color-panel)] p-5 shadow-[var(--shadow-panel)] transition-transform duration-[var(--motion-base)] ease-[var(--motion-emphasized)] md:hidden ${
                    mobileNavOpen ? "translate-x-0" : "-translate-x-full"
                }`}>
                <div className="flex items-start justify-between gap-3">
                    <div>
                        <p className="text-[10px] font-semibold uppercase tracking-[0.25em] text-[var(--color-accent)]">
                            ReservoirAI
                        </p>
                        <h1 className="mt-1 text-lg font-semibold leading-tight text-[var(--color-ink)]">
                            Code Signal Dashboard
                        </h1>
                    </div>
                    <button
                        data-testid="mobile-menu-close"
                        type="button"
                        onClick={() => setMobileNavOpen(false)}
                        aria-label="Close navigation menu"
                        className="flex h-7 w-7 items-center justify-center rounded-md border border-[var(--color-line)] text-[var(--color-ink-muted)] transition-colors hover:text-[var(--color-ink)]">
                        <IconX size={13} />
                    </button>
                </div>
                <p className="mt-1.5 text-xs text-[var(--color-ink-muted)]">
                    Executive summary + technical drill-down for cross-repo
                    quality signals.
                </p>
                <div className="mt-4 flex items-center justify-between gap-3">
                    <StatusBadge online={backendOnline} />
                    <ThemeToggle />
                </div>
                {navBlock(false, true)}
            </aside>

            {/* ── Main layout ── */}
            <div className="flex min-h-screen w-full">
                {/* ── Desktop sidebar ── */}
                <aside
                    data-testid="desktop-sidebar"
                    style={{ width: sidebarWidth }}
                    className="sticky top-0 hidden h-screen shrink-0 flex-col overflow-hidden border-r border-[var(--color-line)] bg-[var(--color-panel)] p-4 shadow-[var(--shadow-panel)] transition-[width] duration-[var(--motion-base)] ease-[var(--motion-standard)] md:flex">
                    {/* Brand header */}
                    <div
                        className={`flex items-center gap-3 ${desktopCollapsed ? "justify-center" : "justify-between"}`}>
                        {!desktopCollapsed && (
                            <div className="min-w-0">
                                <p className="text-[10px] font-semibold uppercase tracking-[0.25em] text-[var(--color-accent)]">
                                    ReservoirAI
                                </p>
                                <h1 className="mt-0.5 truncate text-lg font-semibold leading-tight text-[var(--color-ink)]">
                                    Code Signal
                                </h1>
                            </div>
                        )}
                        <button
                            data-testid="desktop-sidebar-toggle"
                            type="button"
                            aria-label={
                                desktopCollapsed
                                    ? "Expand sidebar"
                                    : "Collapse sidebar"
                            }
                            onClick={() =>
                                setDesktopCollapsed((current) => !current)
                            }
                            className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border border-[var(--color-line)] text-[var(--color-ink-muted)] transition-colors duration-[var(--motion-fast)] hover:border-[var(--color-accent)] hover:text-[var(--color-ink)]">
                            {desktopCollapsed ? (
                                <IconChevronRight size={13} />
                            ) : (
                                <IconChevronLeft size={13} />
                            )}
                        </button>
                    </div>

                    {/* Status badge */}
                    <div
                        className={`mt-4 ${desktopCollapsed ? "flex justify-center" : ""}`}>
                        {desktopCollapsed ? (
                            <StatusBadge online={backendOnline} compact />
                        ) : (
                            <StatusBadge online={backendOnline} />
                        )}
                    </div>

                    {/* Theme toggle */}
                    <div
                        className={`mt-3 ${desktopCollapsed ? "flex justify-center" : ""}`}>
                        <ThemeToggle compact={desktopCollapsed} />
                    </div>

                    {navBlock(desktopCollapsed)}
                </aside>

                {/* ── Page content ── */}
                <main className="app-shell-fade min-w-0 flex-1 space-y-4 p-[var(--shell-content-gutter)]">
                    {children}
                </main>
            </div>
        </div>
    );
}
