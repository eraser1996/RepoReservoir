export class ApiError extends Error {
    statusCode?: number;

    constructor(message: string, statusCode?: number) {
        super(message);
        this.name = "ApiError";
        this.statusCode = statusCode;
    }
}

export async function fetchJson<T>(
    url: string,
    options?: RequestInit,
    timeoutMs = 8000,
): Promise<T> {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);

    try {
        const response = await fetch(url, {
            ...options,
            signal: controller.signal,
            headers: {
                Accept: "application/json",
                ...(options?.headers || {}),
            },
            cache: "no-store",
        });

        if (!response.ok) {
            throw new ApiError(
                `Request failed (${response.status})`,
                response.status,
            );
        }

        return (await response.json()) as T;
    } catch (error) {
        if (error instanceof ApiError) {
            throw error;
        }

        if (error instanceof DOMException && error.name === "AbortError") {
            throw new ApiError("Request timed out");
        }

        if (error instanceof Error) {
            throw new ApiError(error.message);
        }

        throw new ApiError("Unexpected API error");
    } finally {
        clearTimeout(timer);
    }
}
