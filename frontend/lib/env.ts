const fallbackApiUrl = "http://localhost:8000";

export function getBackendApiUrl(): string {
    return (
        process.env.NEXT_PUBLIC_BACKEND_API_URL?.trim() || fallbackApiUrl
    ).replace(/\/$/, "");
}

export function getBackendDocsUrl(): string {
    return (
        process.env.NEXT_PUBLIC_BACKEND_DOCS_URL?.trim() || getBackendApiUrl()
    ).replace(/\/$/, "");
}
