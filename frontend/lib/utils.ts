export function formatPercent(value: number): string {
    return `${value.toFixed(2)}%`;
}

export function safeInt(input: unknown, fallback = 0): number {
    return typeof input === "number" && Number.isFinite(input)
        ? Math.trunc(input)
        : fallback;
}

export function safeFloat(input: unknown, fallback = 0): number {
    return typeof input === "number" && Number.isFinite(input)
        ? input
        : fallback;
}

export function safeString(input: unknown, fallback = ""): string {
    return typeof input === "string" ? input : fallback;
}
