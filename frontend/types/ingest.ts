export type IngestFileRequest = {
    repo: string;
    path: string;
    content: string;
    commit_sha?: string;
};

export type IngestFileResponse = {
    raw_file_id: string;
    chunk_ids: string[];
};

export type IngestRepoFileItem = {
    path: string;
    content: string;
};

export type IngestRepoRequest = {
    repo: string;
    commit_sha?: string;
    files: IngestRepoFileItem[];
};

export type IngestRepoFileResult = {
    path: string;
    ok: boolean;
    raw_file_id: string | null;
    chunk_ids: string[];
    error: string | null;
};

export type IngestRepoResponse = {
    ingested: number;
    failed: number;
    results: IngestRepoFileResult[];
};

export type IngestRepoFromPathRequest = {
    repo: string;
    path: string;
    commit_sha?: string;
};

export type IngestRepoPathsResponse = {
    base: string;
    paths: string[];
};
