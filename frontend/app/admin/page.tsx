"use client";

import { useEffect, useMemo, useState } from "react";
import { DashboardFrame } from "@/components/dashboard-frame";
import { SectionHeader } from "@/components/section-header";
import { StatePanel } from "@/components/state-panel";
import { TableShell } from "@/components/table-shell";
import { IconFolder, IconRefresh } from "@/components/icons";
import { getHealth } from "@/lib/api/dashboard";
import {
    getIngestRepoPaths,
    normalizeIngestError,
    postIngestFile,
    postIngestRepo,
    postIngestRepoFromPath,
} from "@/lib/api/ingest";
import { useAsyncResource } from "@/hooks/use-async-resource";
import type {
    IngestFileRequest,
    IngestFileResponse,
    IngestRepoFileItem,
    IngestRepoResponse,
} from "@/types/ingest";

type RunState<T> = {
    loading: boolean;
    error: string | null;
    requestJson: string;
    responseJson: string;
    result: T | null;
};

const REPO_PATTERN = /^[^/\s]+\/[^/\s]+$/;

const STORAGE_KEYS = {
    single: "rr_admin_single_file_payload_v1",
    repoJson: "rr_admin_repo_json_payload_v1",
    repoBuilder: "rr_admin_repo_builder_payload_v1",
    path: "rr_admin_path_payload_v1",
};

function defaultRunState<T>(): RunState<T> {
    return {
        loading: false,
        error: null,
        requestJson: "",
        responseJson: "",
        result: null,
    };
}

function pretty(value: unknown): string {
    return JSON.stringify(value, null, 2);
}

function parseJson<T>(value: string): T {
    return JSON.parse(value) as T;
}

function toRepoRequest(
    input: unknown,
): { repo: string; commit_sha?: string; files: IngestRepoFileItem[] } | null {
    if (!input || typeof input !== "object") {
        return null;
    }

    const source = input as Record<string, unknown>;
    const repo = typeof source.repo === "string" ? source.repo : "";
    const commitSha =
        typeof source.commit_sha === "string" ? source.commit_sha : undefined;

    if (!Array.isArray(source.files)) {
        return null;
    }

    const files: IngestRepoFileItem[] = [];
    for (const item of source.files) {
        if (!item || typeof item !== "object") {
            return null;
        }
        const file = item as Record<string, unknown>;
        if (typeof file.path !== "string" || typeof file.content !== "string") {
            return null;
        }
        files.push({ path: file.path, content: file.content });
    }

    return { repo, commit_sha: commitSha, files };
}

function summarizeRepoResponse(data: IngestRepoResponse): {
    successRate: string;
    firstError: string;
} {
    const total = data.ingested + data.failed;
    const successRate =
        total > 0 ? `${((data.ingested / total) * 100).toFixed(1)}%` : "0.0%";
    const firstError = data.results.find((item) => !item.ok)?.error ?? "None";
    return { successRate, firstError };
}

async function copyText(value: string): Promise<void> {
    if (!value) {
        return;
    }
    try {
        await navigator.clipboard.writeText(value);
    } catch {
        // Clipboard is best-effort in browser contexts.
    }
}

function isRepoNameValid(value: string): boolean {
    return REPO_PATTERN.test(value.trim());
}

function ServerPathSelector({
    value,
    onChange,
}: {
    value: string;
    onChange: (path: string) => void;
}): React.JSX.Element {
    const [slots, setSlots] = useState<string[]>([]);
    const [base, setBase] = useState<string>("");
    const [slotsStatus, setSlotsStatus] = useState<"loading" | "ok" | "error">(
        "loading",
    );
    const [slotsError, setSlotsError] = useState<string | null>(null);
    const [mode, setMode] = useState<"slot" | "custom">("slot");

    useEffect(() => {
        getIngestRepoPaths()
            .then((data) => {
                setBase(data.base);
                setSlots(data.paths);
                setSlotsStatus("ok");
                if (
                    value &&
                    data.paths.length > 0 &&
                    !data.paths.includes(value)
                ) {
                    setMode("custom");
                }
            })
            .catch((err: unknown) => {
                setSlotsError(normalizeIngestError(err));
                setSlotsStatus("error");
                setMode("custom");
            });
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, []);

    const customInput = (
        <input
            type="text"
            className="w-full rounded-md border border-[var(--color-line)] px-3 py-2"
            value={value}
            onChange={(e) => onChange(e.target.value)}
            placeholder="/data/repos/repo1"
        />
    );

    if (slotsStatus === "loading") {
        return (
            <p className="mt-1 text-xs text-[var(--color-ink-muted)]">
                Loading mounted paths…
            </p>
        );
    }

    if (slotsStatus === "error") {
        return (
            <div className="mt-1 space-y-2">
                <p className="rounded-md border border-[var(--color-state-error-border)] bg-[var(--color-state-error-bg)] px-3 py-2 text-xs text-[var(--color-state-error-ink)]">
                    {slotsError}
                </p>
                {customInput}
            </div>
        );
    }

    return (
        <div className="mt-1 space-y-2">
            {slots.length > 0 && (
                <div className="flex gap-2">
                    <button
                        type="button"
                        onClick={() => setMode("slot")}
                        className={`rounded-md px-3 py-1.5 text-xs ${
                            mode === "slot"
                                ? "bg-[var(--color-accent)] text-[var(--color-ink-inverse)]"
                                : "border border-[var(--color-line)]"
                        }`}>
                        Mounted slots
                    </button>
                    <button
                        type="button"
                        onClick={() => setMode("custom")}
                        className={`rounded-md px-3 py-1.5 text-xs ${
                            mode === "custom"
                                ? "bg-[var(--color-accent)] text-[var(--color-ink-inverse)]"
                                : "border border-[var(--color-line)]"
                        }`}>
                        Custom path
                    </button>
                </div>
            )}
            {mode === "slot" && slots.length > 0 ? (
                <div className="space-y-1.5">
                    {slots.map((slot) => (
                        <button
                            key={slot}
                            type="button"
                            onClick={() => onChange(slot)}
                            className={`flex w-full items-center gap-2 rounded-md border px-3 py-2.5 text-left text-sm transition-colors duration-[var(--motion-fast)] ${
                                value === slot
                                    ? "border-[var(--color-accent)] bg-[var(--color-accent)]/10 font-medium text-[var(--color-ink)]"
                                    : "border-[var(--color-line)] text-[var(--color-ink-muted)] hover:border-[var(--color-accent)] hover:bg-[var(--color-panel-soft)] hover:text-[var(--color-ink)]"
                            }`}>
                            <IconFolder size={14} className="shrink-0" />
                            <code className="text-xs">{slot}</code>
                        </button>
                    ))}
                    <p className="text-xs text-[var(--color-ink-muted)]">
                        Base:{" "}
                        <code className="rounded bg-[var(--color-panel-soft)] px-1">
                            {base}
                        </code>
                        . Add more mounts via{" "}
                        <code className="rounded bg-[var(--color-panel-soft)] px-1">
                            INGEST_REPO1_HOST_PATH
                        </code>{" "}
                        and{" "}
                        <code className="rounded bg-[var(--color-panel-soft)] px-1">
                            INGEST_REPO2_HOST_PATH
                        </code>{" "}
                        in{" "}
                        <code className="rounded bg-[var(--color-panel-soft)] px-1">
                            .env
                        </code>
                        .
                    </p>
                </div>
            ) : (
                customInput
            )}
        </div>
    );
}

export default function AdminPage(): React.JSX.Element {
    const health = useAsyncResource(getHealth);

    const [singleForm, setSingleForm] = useState<IngestFileRequest>({
        repo: "",
        path: "",
        content: "",
        commit_sha: "ingest",
    });
    const [singleRun, setSingleRun] =
        useState<RunState<IngestFileResponse>>(defaultRunState());

    const [repoJson, setRepoJson] = useState<string>(
        '{\n  "repo": "org/repo",\n  "commit_sha": "ingest",\n  "files": [\n    {\n      "path": "src/example.py",\n      "content": "def hello():\\n    return \\\"world\\\"\\n"\n    }\n  ]\n}',
    );
    const [repoBuilder, setRepoBuilder] = useState<{
        repo: string;
        commit_sha: string;
        files: IngestRepoFileItem[];
    }>({
        repo: "",
        commit_sha: "ingest",
        files: [{ path: "", content: "" }],
    });
    const [repoMode, setRepoMode] = useState<"json" | "builder">("json");
    const [repoRun, setRepoRun] =
        useState<RunState<IngestRepoResponse>>(defaultRunState());

    const [pathForm, setPathForm] = useState({
        repo: "",
        path: "",
        commit_sha: "ingest",
    });
    const [pathRun, setPathRun] =
        useState<RunState<IngestRepoResponse>>(defaultRunState());

    useEffect(() => {
        const saved = localStorage.getItem(STORAGE_KEYS.single);
        if (saved) {
            try {
                setSingleForm(parseJson<IngestFileRequest>(saved));
            } catch {
                // Ignore corrupted local state.
            }
        }
        const savedRepoJson = localStorage.getItem(STORAGE_KEYS.repoJson);
        if (savedRepoJson) {
            setRepoJson(savedRepoJson);
        }
        const savedRepoBuilder = localStorage.getItem(STORAGE_KEYS.repoBuilder);
        if (savedRepoBuilder) {
            try {
                setRepoBuilder(parseJson(savedRepoBuilder));
            } catch {
                // Ignore corrupted local state.
            }
        }
        const savedPath = localStorage.getItem(STORAGE_KEYS.path);
        if (savedPath) {
            try {
                setPathForm(parseJson(savedPath));
            } catch {
                // Ignore corrupted local state.
            }
        }
    }, []);

    useEffect(() => {
        localStorage.setItem(STORAGE_KEYS.single, pretty(singleForm));
    }, [singleForm]);

    useEffect(() => {
        localStorage.setItem(STORAGE_KEYS.repoJson, repoJson);
    }, [repoJson]);

    useEffect(() => {
        localStorage.setItem(STORAGE_KEYS.repoBuilder, pretty(repoBuilder));
    }, [repoBuilder]);

    useEffect(() => {
        localStorage.setItem(STORAGE_KEYS.path, pretty(pathForm));
    }, [pathForm]);

    const singleValidation = useMemo(() => {
        if (!singleForm.repo.trim() || !singleForm.path.trim()) {
            return "Repo and path are required.";
        }
        if (!isRepoNameValid(singleForm.repo)) {
            return "Repo should look like org/repo.";
        }
        if (!singleForm.content.trim()) {
            return "Content is required.";
        }
        return null;
    }, [singleForm]);

    const pathValidation = useMemo(() => {
        if (!pathForm.repo.trim() || !pathForm.path.trim()) {
            return "Repo and server path are required.";
        }
        if (!isRepoNameValid(pathForm.repo)) {
            return "Repo should look like org/repo.";
        }
        return null;
    }, [pathForm]);

    async function runSingleIngest(): Promise<void> {
        if (singleValidation) {
            setSingleRun((current) => ({
                ...current,
                error: singleValidation,
            }));
            return;
        }

        const body: IngestFileRequest = {
            repo: singleForm.repo,
            path: singleForm.path,
            content: singleForm.content,
            commit_sha: singleForm.commit_sha || "ingest",
        };

        setSingleRun({
            ...defaultRunState(),
            loading: true,
            requestJson: pretty(body),
        });

        try {
            const data = await postIngestFile(body);
            setSingleRun({
                loading: false,
                error: null,
                requestJson: pretty(body),
                responseJson: pretty(data),
                result: data,
            });
            localStorage.setItem(STORAGE_KEYS.single, pretty(body));
        } catch (error) {
            setSingleRun((current) => ({
                ...current,
                loading: false,
                error: normalizeIngestError(error),
            }));
        }
    }

    async function runRepoIngest(): Promise<void> {
        let body: {
            repo: string;
            commit_sha?: string;
            files: IngestRepoFileItem[];
        } | null = null;
        try {
            if (repoMode === "json") {
                body = toRepoRequest(parseJson<unknown>(repoJson));
            } else {
                body = {
                    repo: repoBuilder.repo,
                    commit_sha: repoBuilder.commit_sha || "ingest",
                    files: repoBuilder.files,
                };
            }
        } catch {
            setRepoRun((current) => ({
                ...current,
                error: "Invalid JSON payload.",
            }));
            return;
        }

        if (!body) {
            setRepoRun((current) => ({
                ...current,
                error: "Payload must include repo and files[] with path/content strings.",
            }));
            return;
        }

        const repo = body.repo.trim();
        const files = body.files;

        if (!isRepoNameValid(repo)) {
            setRepoRun((current) => ({
                ...current,
                error: "Repo should look like org/repo.",
            }));
            return;
        }

        if (files.length === 0) {
            setRepoRun((current) => ({
                ...current,
                error: "Provide at least one file in files[].",
            }));
            return;
        }

        const warningSize = JSON.stringify(body).length;
        if (warningSize > 10_000_000) {
            setRepoRun((current) => ({
                ...current,
                error: "Payload is very large (>10MB). Consider reducing file set to avoid request failure.",
            }));
            return;
        }

        setRepoRun({
            ...defaultRunState(),
            loading: true,
            requestJson: pretty(body),
        });

        try {
            const data = await postIngestRepo(body);
            setRepoRun({
                loading: false,
                error: null,
                requestJson: pretty(body),
                responseJson: pretty(data),
                result: data,
            });
            if (repoMode === "json") {
                localStorage.setItem(STORAGE_KEYS.repoJson, pretty(body));
            } else {
                localStorage.setItem(
                    STORAGE_KEYS.repoBuilder,
                    pretty(repoBuilder),
                );
            }
        } catch (error) {
            setRepoRun((current) => ({
                ...current,
                loading: false,
                error: normalizeIngestError(error),
            }));
        }
    }

    async function runPathIngest(): Promise<void> {
        if (pathValidation) {
            setPathRun((current) => ({ ...current, error: pathValidation }));
            return;
        }

        const body = {
            repo: pathForm.repo,
            path: pathForm.path,
            commit_sha: pathForm.commit_sha || "ingest",
        };

        setPathRun({
            ...defaultRunState(),
            loading: true,
            requestJson: pretty(body),
        });

        try {
            const data = await postIngestRepoFromPath(body);
            setPathRun({
                loading: false,
                error: null,
                requestJson: pretty(body),
                responseJson: pretty(data),
                result: data,
            });
            localStorage.setItem(STORAGE_KEYS.path, pretty(body));
        } catch (error) {
            setPathRun((current) => ({
                ...current,
                loading: false,
                error: normalizeIngestError(error),
            }));
        }
    }

    return (
        <DashboardFrame>
            <SectionHeader
                title="Admin Ingest Panel"
                subtitle="Operator tools for in-browser ingest testing and payload debugging."
                action={
                    <button
                        onClick={() => void health.refresh()}
                        className="inline-flex items-center gap-2 rounded-lg bg-[var(--color-accent)] px-4 py-2 text-sm font-semibold text-[var(--color-ink-inverse)] transition-all duration-[var(--motion-fast)] hover:opacity-90 active:scale-[0.98]">
                        <IconRefresh size={14} />
                        Refresh Health
                    </button>
                }
            />

            <StatePanel
                title="Safety Notice"
                tone="info"
                message="No-auth v1 operator surface. Use only in local/dev or controlled environments."
                details={[
                    "Endpoints: /ingest/file, /ingest/repo, /ingest/repo-from-path",
                    "Do not expose this route publicly without auth in a future phase.",
                ]}
            />

            <TableShell title="Diagnostics (/health)">
                {health.status === "loading" ? (
                    <p className="text-sm text-[var(--color-ink-muted)]">
                        Checking backend health...
                    </p>
                ) : null}
                {health.status === "error" ? (
                    <p className="text-sm text-[var(--color-state-error-ink)]">
                        {health.error}
                    </p>
                ) : null}
                {health.status === "success" && health.data ? (
                    <div className="grid grid-cols-1 gap-2 text-sm text-[var(--color-ink)] md:grid-cols-2">
                        <p>Status: {health.data.status}</p>
                        <p>
                            DB configured:{" "}
                            {health.data.database_configured ? "yes" : "no"}
                        </p>
                        <p>
                            DB reachable:{" "}
                            {health.data.database_reachable ? "yes" : "no"}
                        </p>
                        <p>
                            Webhook secret:{" "}
                            {health.data.webhook_secret_configured
                                ? "yes"
                                : "no"}
                        </p>
                    </div>
                ) : null}
            </TableShell>

            <TableShell title="Single File Ingest (POST /ingest/file)">
                <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                    <label className="text-sm">
                        Repo (org/repo)
                        <input
                            className="mt-1 w-full rounded-md border border-[var(--color-line)] px-3 py-2"
                            value={singleForm.repo}
                            onChange={(event) =>
                                setSingleForm((current) => ({
                                    ...current,
                                    repo: event.target.value,
                                }))
                            }
                        />
                    </label>
                    <label className="text-sm">
                        Path
                        <input
                            className="mt-1 w-full rounded-md border border-[var(--color-line)] px-3 py-2"
                            value={singleForm.path}
                            onChange={(event) =>
                                setSingleForm((current) => ({
                                    ...current,
                                    path: event.target.value,
                                }))
                            }
                        />
                    </label>
                    <label className="text-sm">
                        Commit SHA
                        <input
                            className="mt-1 w-full rounded-md border border-[var(--color-line)] px-3 py-2"
                            value={singleForm.commit_sha ?? ""}
                            onChange={(event) =>
                                setSingleForm((current) => ({
                                    ...current,
                                    commit_sha: event.target.value,
                                }))
                            }
                        />
                    </label>
                </div>
                <label className="mt-3 block text-sm">
                    Content
                    <textarea
                        className="mt-1 min-h-[180px] w-full rounded-md border border-[var(--color-line)] px-3 py-2 font-mono text-xs"
                        value={singleForm.content}
                        onChange={(event) =>
                            setSingleForm((current) => ({
                                ...current,
                                content: event.target.value,
                            }))
                        }
                    />
                </label>
                <div className="mt-3 flex flex-wrap gap-2">
                    <button
                        type="button"
                        disabled={singleRun.loading}
                        onClick={() => void runSingleIngest()}
                        className="rounded-md bg-[var(--color-accent)] px-3 py-2 text-sm font-semibold text-[var(--color-ink-inverse)] disabled:opacity-60">
                        {singleRun.loading
                            ? "Running..."
                            : "Run Single File Ingest"}
                    </button>
                    <button
                        type="button"
                        onClick={() => void copyText(singleRun.requestJson)}
                        className="rounded-md border border-[var(--color-line)] px-3 py-2 text-sm">
                        Copy Request JSON
                    </button>
                    <button
                        type="button"
                        onClick={() => void copyText(singleRun.responseJson)}
                        className="rounded-md border border-[var(--color-line)] px-3 py-2 text-sm">
                        Copy Response JSON
                    </button>
                </div>
                {singleRun.error ? (
                    <p className="mt-2 text-sm text-[var(--color-state-error-ink)]">
                        {singleRun.error}
                    </p>
                ) : null}
                {singleRun.result ? (
                    <div className="mt-3 rounded-md border border-[var(--color-line)] bg-[var(--color-panel)] p-3 text-sm">
                        <p>raw_file_id: {singleRun.result.raw_file_id}</p>
                        <p>chunk_ids: {singleRun.result.chunk_ids.length}</p>
                        <details className="mt-2">
                            <summary className="cursor-pointer">
                                Raw JSON
                            </summary>
                            <pre className="mt-2 overflow-auto rounded bg-[var(--color-panel-soft)] p-2 text-xs">
                                {singleRun.responseJson}
                            </pre>
                        </details>
                    </div>
                ) : null}
            </TableShell>

            <TableShell title="Repo Payload Ingest (POST /ingest/repo)">
                <div className="mb-3 flex gap-2">
                    <button
                        type="button"
                        onClick={() => setRepoMode("json")}
                        className={`rounded-md px-3 py-2 text-sm ${repoMode === "json" ? "bg-[var(--color-accent)] text-[var(--color-ink-inverse)]" : "border border-[var(--color-line)]"}`}>
                        JSON Editor
                    </button>
                    <button
                        type="button"
                        onClick={() => setRepoMode("builder")}
                        className={`rounded-md px-3 py-2 text-sm ${repoMode === "builder" ? "bg-[var(--color-accent)] text-[var(--color-ink-inverse)]" : "border border-[var(--color-line)]"}`}>
                        File Builder
                    </button>
                </div>

                {repoMode === "json" ? (
                    <textarea
                        className="min-h-[220px] w-full rounded-md border border-[var(--color-line)] px-3 py-2 font-mono text-xs"
                        value={repoJson}
                        onChange={(event) => setRepoJson(event.target.value)}
                    />
                ) : (
                    <div className="space-y-3">
                        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                            <label className="text-sm">
                                Repo (org/repo)
                                <input
                                    className="mt-1 w-full rounded-md border border-[var(--color-line)] px-3 py-2"
                                    value={repoBuilder.repo}
                                    onChange={(event) =>
                                        setRepoBuilder((current) => ({
                                            ...current,
                                            repo: event.target.value,
                                        }))
                                    }
                                />
                            </label>
                            <label className="text-sm">
                                Commit SHA
                                <input
                                    className="mt-1 w-full rounded-md border border-[var(--color-line)] px-3 py-2"
                                    value={repoBuilder.commit_sha}
                                    onChange={(event) =>
                                        setRepoBuilder((current) => ({
                                            ...current,
                                            commit_sha: event.target.value,
                                        }))
                                    }
                                />
                            </label>
                        </div>

                        {repoBuilder.files.map((file, index) => (
                            <div
                                key={`file-${index}`}
                                className="rounded-md border border-[var(--color-line)] p-3">
                                <label className="text-sm">
                                    File Path
                                    <input
                                        className="mt-1 w-full rounded-md border border-[var(--color-line)] px-3 py-2"
                                        value={file.path}
                                        onChange={(event) =>
                                            setRepoBuilder((current) => {
                                                const next = [...current.files];
                                                next[index] = {
                                                    ...next[index],
                                                    path: event.target.value,
                                                };
                                                return {
                                                    ...current,
                                                    files: next,
                                                };
                                            })
                                        }
                                    />
                                </label>
                                <label className="mt-2 block text-sm">
                                    Content
                                    <textarea
                                        className="mt-1 min-h-[120px] w-full rounded-md border border-[var(--color-line)] px-3 py-2 font-mono text-xs"
                                        value={file.content}
                                        onChange={(event) =>
                                            setRepoBuilder((current) => {
                                                const next = [...current.files];
                                                next[index] = {
                                                    ...next[index],
                                                    content: event.target.value,
                                                };
                                                return {
                                                    ...current,
                                                    files: next,
                                                };
                                            })
                                        }
                                    />
                                </label>
                            </div>
                        ))}

                        <div className="flex flex-wrap gap-2">
                            <button
                                type="button"
                                onClick={() =>
                                    setRepoBuilder((current) => ({
                                        ...current,
                                        files: [
                                            ...current.files,
                                            { path: "", content: "" },
                                        ],
                                    }))
                                }
                                className="rounded-md border border-[var(--color-line)] px-3 py-2 text-sm">
                                Add File
                            </button>
                            <button
                                type="button"
                                onClick={() =>
                                    setRepoBuilder((current) => ({
                                        ...current,
                                        files:
                                            current.files.length > 1
                                                ? current.files.slice(0, -1)
                                                : current.files,
                                    }))
                                }
                                className="rounded-md border border-[var(--color-line)] px-3 py-2 text-sm">
                                Remove Last
                            </button>
                        </div>
                    </div>
                )}

                <div className="mt-3 flex flex-wrap gap-2">
                    <button
                        type="button"
                        disabled={repoRun.loading}
                        onClick={() => void runRepoIngest()}
                        className="rounded-md bg-[var(--color-accent)] px-3 py-2 text-sm font-semibold text-[var(--color-ink-inverse)] disabled:opacity-60">
                        {repoRun.loading ? "Running..." : "Run Repo Ingest"}
                    </button>
                    <button
                        type="button"
                        onClick={() => void copyText(repoRun.requestJson)}
                        className="rounded-md border border-[var(--color-line)] px-3 py-2 text-sm">
                        Copy Request JSON
                    </button>
                    <button
                        type="button"
                        onClick={() => void copyText(repoRun.responseJson)}
                        className="rounded-md border border-[var(--color-line)] px-3 py-2 text-sm">
                        Copy Response JSON
                    </button>
                </div>

                {repoRun.error ? (
                    <p className="mt-2 text-sm text-[var(--color-state-error-ink)]">
                        {repoRun.error}
                    </p>
                ) : null}

                {repoRun.result ? (
                    <div className="mt-3 space-y-3">
                        <div className="grid grid-cols-1 gap-2 rounded-md border border-[var(--color-line)] bg-[var(--color-panel)] p-3 text-sm md:grid-cols-4">
                            <p>Ingested: {repoRun.result.ingested}</p>
                            <p>Failed: {repoRun.result.failed}</p>
                            <p>
                                Success:{" "}
                                {
                                    summarizeRepoResponse(repoRun.result)
                                        .successRate
                                }
                            </p>
                            <p>
                                First error:{" "}
                                {
                                    summarizeRepoResponse(repoRun.result)
                                        .firstError
                                }
                            </p>
                        </div>
                        <div className="overflow-auto rounded-md border border-[var(--color-line)]">
                            <table className="w-full min-w-[760px] text-left text-xs">
                                <thead className="bg-[var(--color-panel-soft)] text-[var(--color-ink)]">
                                    <tr>
                                        <th className="px-2 py-2">path</th>
                                        <th className="px-2 py-2">ok</th>
                                        <th className="px-2 py-2">
                                            raw_file_id
                                        </th>
                                        <th className="px-2 py-2">
                                            chunk_count
                                        </th>
                                        <th className="px-2 py-2">error</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {repoRun.result.results.map(
                                        (row, index) => (
                                            <tr
                                                key={`${row.path}-${index}`}
                                                className="border-t border-[var(--color-line)]">
                                                <td className="px-2 py-2">
                                                    {row.path}
                                                </td>
                                                <td className="px-2 py-2">
                                                    {row.ok ? "yes" : "no"}
                                                </td>
                                                <td className="px-2 py-2">
                                                    {row.raw_file_id ?? ""}
                                                </td>
                                                <td className="px-2 py-2">
                                                    {row.chunk_ids.length}
                                                </td>
                                                <td className="px-2 py-2">
                                                    {row.error ?? ""}
                                                </td>
                                            </tr>
                                        ),
                                    )}
                                </tbody>
                            </table>
                        </div>
                        <details>
                            <summary className="cursor-pointer text-sm">
                                Raw JSON
                            </summary>
                            <pre className="mt-2 overflow-auto rounded bg-[var(--color-panel-soft)] p-2 text-xs">
                                {repoRun.responseJson}
                            </pre>
                        </details>
                    </div>
                ) : null}
            </TableShell>

            <TableShell title="Path-Based Ingest (POST /ingest/repo-from-path)">
                <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                    <label className="text-sm">
                        Repo (org/repo)
                        <input
                            className="mt-1 w-full rounded-md border border-[var(--color-line)] px-3 py-2"
                            value={pathForm.repo}
                            onChange={(event) =>
                                setPathForm((current) => ({
                                    ...current,
                                    repo: event.target.value,
                                }))
                            }
                        />
                    </label>
                    <label className="text-sm">
                        Server path
                        <ServerPathSelector
                            value={pathForm.path}
                            onChange={(path) =>
                                setPathForm((current) => ({ ...current, path }))
                            }
                        />
                    </label>
                    <label className="text-sm">
                        Commit SHA
                        <input
                            className="mt-1 w-full rounded-md border border-[var(--color-line)] px-3 py-2"
                            value={pathForm.commit_sha}
                            onChange={(event) =>
                                setPathForm((current) => ({
                                    ...current,
                                    commit_sha: event.target.value,
                                }))
                            }
                        />
                    </label>
                </div>

                <div className="mt-3 flex flex-wrap gap-2">
                    <button
                        type="button"
                        disabled={pathRun.loading}
                        onClick={() => void runPathIngest()}
                        className="rounded-md bg-[var(--color-accent)] px-3 py-2 text-sm font-semibold text-[var(--color-ink-inverse)] disabled:opacity-60">
                        {pathRun.loading ? "Running..." : "Run Path Ingest"}
                    </button>
                    <button
                        type="button"
                        onClick={() => void copyText(pathRun.requestJson)}
                        className="rounded-md border border-[var(--color-line)] px-3 py-2 text-sm">
                        Copy Request JSON
                    </button>
                    <button
                        type="button"
                        onClick={() => void copyText(pathRun.responseJson)}
                        className="rounded-md border border-[var(--color-line)] px-3 py-2 text-sm">
                        Copy Response JSON
                    </button>
                </div>

                {pathRun.error ? (
                    <p className="mt-2 text-sm text-[var(--color-state-error-ink)]">
                        {pathRun.error}
                    </p>
                ) : null}

                {pathRun.result ? (
                    <div className="mt-3 space-y-3">
                        <div className="grid grid-cols-1 gap-2 rounded-md border border-[var(--color-line)] bg-[var(--color-panel)] p-3 text-sm md:grid-cols-4">
                            <p>Ingested: {pathRun.result.ingested}</p>
                            <p>Failed: {pathRun.result.failed}</p>
                            <p>
                                Success:{" "}
                                {
                                    summarizeRepoResponse(pathRun.result)
                                        .successRate
                                }
                            </p>
                            <p>
                                First error:{" "}
                                {
                                    summarizeRepoResponse(pathRun.result)
                                        .firstError
                                }
                            </p>
                        </div>
                        <details>
                            <summary className="cursor-pointer text-sm">
                                Raw JSON
                            </summary>
                            <pre className="mt-2 overflow-auto rounded bg-[var(--color-panel-soft)] p-2 text-xs">
                                {pathRun.responseJson}
                            </pre>
                        </details>
                    </div>
                ) : null}
            </TableShell>
        </DashboardFrame>
    );
}
