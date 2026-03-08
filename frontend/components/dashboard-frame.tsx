"use client";

import { getHealth } from "@/lib/api/dashboard";
import { useAsyncResource } from "@/hooks/use-async-resource";
import { DashboardShell } from "@/components/dashboard-shell";

type DashboardFrameProps = {
    children: React.ReactNode;
};

export function DashboardFrame({
    children,
}: DashboardFrameProps): React.JSX.Element {
    const health = useAsyncResource(getHealth);
    const backendOnline =
        health.status === "success" && health.data?.status === "ok";

    return (
        <DashboardShell
            backendOnline={backendOnline}
            health={health.data}
            healthError={health.status === "error" ? health.error : null}>
            {children}
        </DashboardShell>
    );
}
