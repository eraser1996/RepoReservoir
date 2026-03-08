import { getBackendApiUrl } from "@/lib/env";
import { ApiError, fetchJson } from "@/lib/http";
import { safeInt, safeString } from "@/lib/utils";
import type {
    IngestFileRequest,
    IngestFileResponse,
    IngestRepoFileResult,
    IngestRepoFromPathRequest,
    IngestRepoPathsResponse,
    IngestRepoRequest,
    IngestRepoResponse,
} from "@/types/ingest";

function endpoint(path: string): string {
    return `${getBackendApiUrl()}${path}`;
}

function asObject(input: unknown): Record<string, unknown> {
    return input && typeof input === "object"
        ? (input as Record<string, unknown>)
        : {};
}

function asStringArray(input: unknown): string[] {
    if (!Array.isArray(input)) {
        return [];
    }
    return input.map((item) => safeString(item)).filter(Boolean);
}

function mapIngestFileResponse(input: unknown): IngestFileResponse {
    const source = asObject(input);
    return {
        raw_file_id: safeString(source.raw_file_id),
        chunk_ids: asStringArray(source.chunk_ids),
    };
}

function mapIngestRepoFileResult(input: unknown): IngestRepoFileResult {
    const source = asObject(input);
    return {
        path: safeString(source.path),
        ok: Boolean(source.ok),
        raw_file_id:
            source.raw_file_id === null ? null : safeString(source.raw_file_id),
        chunk_ids: asStringArray(source.chunk_ids),
        error: source.error === null ? null : safeString(source.error),
    };
}

function mapIngestRepoResponse(input: unknown): IngestRepoResponse {
    const source = asObject(input);
    const results = Array.isArray(source.results)
        ? source.results.map(mapIngestRepoFileResult)
        : [];

    return {
        ingested: safeInt(source.ingested),
        failed: safeInt(source.failed),
        results,
    };
}

function normalizeRepo(value: string): string {
    return value.trim();
}

function normalizePath(value: string): string {
    return value.trim().replace(/\\+/g, "/");
}

export function normalizeIngestError(error: unknown): string {
    if (error instanceof ApiError) {
        if (error.statusCode === 503) {
            return "Path-based ingest is not configured. Set INGEST_REPO_BASE_PATH in backend environment.";
        }
        if (error.statusCode === 403) {
            return "Path is outside INGEST_REPO_BASE_PATH. Use a mounted directory under the configured base.";
        }
        if (error.statusCode === 404) {
            return "Path does not exist on the backend server/container.";
        }
        if (error.statusCode === 400) {
            return "Invalid request payload. Verify repo/path fields and request JSON structure.";
        }
        return error.message;
    }

    if (error instanceof Error) {
        return error.message;
    }

    return "Unexpected ingest error.";
}

export async function postIngestFile(
    body: IngestFileRequest,
): Promise<IngestFileResponse> {
    const payload = await fetchJson<unknown>(
        endpoint("/ingest/file"),
        {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                repo: normalizeRepo(body.repo),
                path: normalizePath(body.path),
                content: body.content,
                commit_sha: body.commit_sha?.trim() || "ingest",
            }),
        },
        20000,
    );
    return mapIngestFileResponse(payload);
}

export async function postIngestRepo(
    body: IngestRepoRequest,
): Promise<IngestRepoResponse> {
    const payload = await fetchJson<unknown>(
        endpoint("/ingest/repo"),
        {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                repo: normalizeRepo(body.repo),
                commit_sha: body.commit_sha?.trim() || "ingest",
                files: body.files.map((item) => ({
                    path: normalizePath(item.path),
                    content: item.content,
                })),
            }),
        },
        45000,
    );
    return mapIngestRepoResponse(payload);
}

export async function getIngestRepoPaths(): Promise<IngestRepoPathsResponse> {
    const payload = await fetchJson<unknown>(
        endpoint("/ingest/repo-paths"),
        { method: "GET" },
        5000,
    );
    const source = asObject(payload);
    return {
        base: safeString(source.base),
        paths: asStringArray(source.paths),
    };
}

export async function postIngestRepoFromPath(
    body: IngestRepoFromPathRequest,
): Promise<IngestRepoResponse> {
    const payload = await fetchJson<unknown>(
        endpoint("/ingest/repo-from-path"),
        {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                repo: normalizeRepo(body.repo),
                path: normalizePath(body.path),
                commit_sha: body.commit_sha?.trim() || "ingest",
            }),
        },
        60000,
    );
    return mapIngestRepoResponse(payload);
}
