"use client";

import { useTheme } from "@/components/theme-provider";
import { IconMoon, IconMonitor, IconSun } from "@/components/icons";

const OPTIONS = [
    { value: "system", label: "System", Icon: IconMonitor },
    { value: "light", label: "Light", Icon: IconSun },
    { value: "dark", label: "Dark", Icon: IconMoon },
] as const;

type ThemeToggleProps = {
    compact?: boolean;
};

export function ThemeToggle({
    compact = false,
}: ThemeToggleProps): React.JSX.Element {
    const { preference, setPreference } = useTheme();

    return (
        <div className="inline-flex items-center">
            <p className="sr-only" id="theme-toggle-label">
                Theme preference
            </p>
            <div
                role="radiogroup"
                aria-labelledby="theme-toggle-label"
                className="inline-flex rounded-xl glass p-0.5">
                {OPTIONS.map((option) => {
                    const selected = preference === option.value;
                    return (
                        <button
                            key={option.value}
                            data-testid={`theme-option-${option.value}`}
                            type="button"
                            role="radio"
                            aria-label={`Switch to ${option.label.toLowerCase()} theme`}
                            aria-checked={selected}
                            title={option.label}
                            onClick={() => setPreference(option.value)}
                            className={`flex h-7 items-center justify-center rounded-lg transition-all duration-[var(--motion-fast)] ${
                                compact ? "w-7" : "gap-1.5 px-2.5"
                            } ${
                                selected
                                    ? "glass-strong text-[var(--color-accent)] shadow-[0_0_10px_var(--color-accent-glow)]"
                                    : "text-[var(--color-ink-muted)] hover:text-[var(--color-ink)]"
                            }`}>
                            <option.Icon size={13} />
                            {!compact && (
                                <span className="text-xs font-medium">
                                    {option.label}
                                </span>
                            )}
                        </button>
                    );
                })}
            </div>
        </div>
    );
}
