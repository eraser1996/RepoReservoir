"use client";

import {
    createContext,
    useContext,
    useEffect,
    useMemo,
    useState,
    type ReactNode,
} from "react";

type ThemePreference = "system" | "light" | "dark";
type ResolvedTheme = "light" | "dark";

type ThemeContextValue = {
    preference: ThemePreference;
    resolvedTheme: ResolvedTheme;
    setPreference: (next: ThemePreference) => void;
};

const STORAGE_KEY = "rr_theme_preference_v1";

const ThemeContext = createContext<ThemeContextValue | null>(null);

function getSystemTheme(): ResolvedTheme {
    if (typeof window === "undefined") {
        return "light";
    }

    return window.matchMedia("(prefers-color-scheme: dark)").matches
        ? "dark"
        : "light";
}

function resolveTheme(preference: ThemePreference): ResolvedTheme {
    if (preference === "system") {
        return getSystemTheme();
    }
    return preference;
}

export function ThemeProvider({
    children,
}: {
    children: ReactNode;
}): React.JSX.Element {
    const [preference, setPreference] = useState<ThemePreference>("system");
    const [resolvedTheme, setResolvedTheme] = useState<ResolvedTheme>("light");

    useEffect(() => {
        const stored = localStorage.getItem(STORAGE_KEY);
        const initialPreference: ThemePreference =
            stored === "light" || stored === "dark" || stored === "system"
                ? stored
                : "system";

        setPreference(initialPreference);
        setResolvedTheme(resolveTheme(initialPreference));
    }, []);

    useEffect(() => {
        const root = document.documentElement;
        const nextResolved = resolveTheme(preference);
        setResolvedTheme(nextResolved);
        root.setAttribute("data-theme", nextResolved);

        localStorage.setItem(STORAGE_KEY, preference);

        if (preference !== "system") {
            return;
        }

        const media = window.matchMedia("(prefers-color-scheme: dark)");
        const handleChange = (): void => {
            const next = media.matches ? "dark" : "light";
            setResolvedTheme(next);
            root.setAttribute("data-theme", next);
        };

        media.addEventListener("change", handleChange);
        return () => {
            media.removeEventListener("change", handleChange);
        };
    }, [preference]);

    const value = useMemo(
        () => ({ preference, resolvedTheme, setPreference }),
        [preference, resolvedTheme],
    );

    return (
        <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>
    );
}

export function useTheme(): ThemeContextValue {
    const value = useContext(ThemeContext);
    if (!value) {
        throw new Error("useTheme must be used within ThemeProvider");
    }
    return value;
}
