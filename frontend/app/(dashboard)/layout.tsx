import { DashboardFrame } from "@/components/dashboard-frame";

export default function DashboardLayout({
    children,
}: {
    children: React.ReactNode;
}): React.JSX.Element {
    return <DashboardFrame>{children}</DashboardFrame>;
}
