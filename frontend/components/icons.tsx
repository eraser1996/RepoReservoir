type IconProps = {
    size?: number;
    className?: string;
};

function Base({
    size = 16,
    children,
    className,
}: IconProps & { children: React.ReactNode }): React.JSX.Element {
    return (
        <svg
            width={size}
            height={size}
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.75"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
            className={className}>
            {children}
        </svg>
    );
}

export function IconHome(props: IconProps): React.JSX.Element {
    return (
        <Base {...props}>
            <path d="M3 9.5L12 3l9 6.5V21h-6v-6H9v6H3V9.5z" />
        </Base>
    );
}

export function IconDuplicate(props: IconProps): React.JSX.Element {
    return (
        <Base {...props}>
            <rect x="9" y="9" width="13" height="13" rx="2" />
            <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" />
        </Base>
    );
}

export function IconCapability(props: IconProps): React.JSX.Element {
    return (
        <Base {...props}>
            <rect x="3" y="3" width="7" height="7" rx="1" />
            <rect x="14" y="3" width="7" height="7" rx="1" />
            <rect x="14" y="14" width="7" height="7" rx="1" />
            <rect x="3" y="14" width="7" height="7" rx="1" />
        </Base>
    );
}

export function IconAdmin(props: IconProps): React.JSX.Element {
    return (
        <Base {...props}>
            <circle cx="12" cy="12" r="3" />
            <path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42" />
        </Base>
    );
}

export function IconChevronLeft(props: IconProps): React.JSX.Element {
    return (
        <Base {...props}>
            <polyline points="15 18 9 12 15 6" />
        </Base>
    );
}

export function IconChevronRight(props: IconProps): React.JSX.Element {
    return (
        <Base {...props}>
            <polyline points="9 18 15 12 9 6" />
        </Base>
    );
}

export function IconMenu(props: IconProps): React.JSX.Element {
    return (
        <Base {...props}>
            <line x1="3" y1="6" x2="21" y2="6" />
            <line x1="3" y1="12" x2="21" y2="12" />
            <line x1="3" y1="18" x2="21" y2="18" />
        </Base>
    );
}

export function IconX(props: IconProps): React.JSX.Element {
    return (
        <Base {...props}>
            <line x1="18" y1="6" x2="6" y2="18" />
            <line x1="6" y1="6" x2="18" y2="18" />
        </Base>
    );
}

export function IconSun(props: IconProps): React.JSX.Element {
    return (
        <Base {...props}>
            <circle cx="12" cy="12" r="5" />
            <line x1="12" y1="1" x2="12" y2="3" />
            <line x1="12" y1="21" x2="12" y2="23" />
            <line x1="4.22" y1="4.22" x2="5.64" y2="5.64" />
            <line x1="18.36" y1="18.36" x2="19.78" y2="19.78" />
            <line x1="1" y1="12" x2="3" y2="12" />
            <line x1="21" y1="12" x2="23" y2="12" />
            <line x1="4.22" y1="19.78" x2="5.64" y2="18.36" />
            <line x1="18.36" y1="5.64" x2="19.78" y2="4.22" />
        </Base>
    );
}

export function IconMoon(props: IconProps): React.JSX.Element {
    return (
        <Base {...props}>
            <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" />
        </Base>
    );
}

export function IconMonitor(props: IconProps): React.JSX.Element {
    return (
        <Base {...props}>
            <rect x="2" y="3" width="20" height="14" rx="2" />
            <line x1="8" y1="21" x2="16" y2="21" />
            <line x1="12" y1="17" x2="12" y2="21" />
        </Base>
    );
}

export function IconExternal(props: IconProps): React.JSX.Element {
    return (
        <Base {...props}>
            <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" />
            <polyline points="15 3 21 3 21 9" />
            <line x1="10" y1="14" x2="21" y2="3" />
        </Base>
    );
}

export function IconInfo(props: IconProps): React.JSX.Element {
    return (
        <Base {...props}>
            <circle cx="12" cy="12" r="10" />
            <line x1="12" y1="16" x2="12" y2="12" />
            <line x1="12" y1="8" x2="12.01" y2="8" />
        </Base>
    );
}

export function IconAlertTriangle(props: IconProps): React.JSX.Element {
    return (
        <Base {...props}>
            <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" />
            <line x1="12" y1="9" x2="12" y2="13" />
            <line x1="12" y1="17" x2="12.01" y2="17" />
        </Base>
    );
}

export function IconRefresh(props: IconProps): React.JSX.Element {
    return (
        <Base {...props}>
            <polyline points="23 4 23 10 17 10" />
            <polyline points="1 20 1 14 7 14" />
            <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15" />
        </Base>
    );
}

export function IconSortAsc(props: IconProps): React.JSX.Element {
    return (
        <Base {...props}>
            <line x1="12" y1="19" x2="12" y2="5" />
            <polyline points="5 12 12 5 19 12" />
        </Base>
    );
}

export function IconSortDesc(props: IconProps): React.JSX.Element {
    return (
        <Base {...props}>
            <line x1="12" y1="5" x2="12" y2="19" />
            <polyline points="19 12 12 19 5 12" />
        </Base>
    );
}

export function IconSort(props: IconProps): React.JSX.Element {
    return (
        <Base {...props}>
            <line x1="8" y1="6" x2="21" y2="6" />
            <line x1="8" y1="12" x2="21" y2="12" />
            <line x1="8" y1="18" x2="21" y2="18" />
            <line x1="3" y1="6" x2="3.01" y2="6" />
            <line x1="3" y1="12" x2="3.01" y2="12" />
            <line x1="3" y1="18" x2="3.01" y2="18" />
        </Base>
    );
}

export function IconFolder(props: IconProps): React.JSX.Element {
    return (
        <Base {...props}>
            <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z" />
        </Base>
    );
}

export function IconDatabase(props: IconProps): React.JSX.Element {
    return (
        <Base {...props}>
            <ellipse cx="12" cy="5" rx="9" ry="3" />
            <path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3" />
            <path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5" />
        </Base>
    );
}
