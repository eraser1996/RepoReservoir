import { describe, expect, it } from "vitest";
import { ApiError } from "@/lib/http";
import { normalizeIngestError } from "@/lib/api/ingest";

describe("normalizeIngestError", () => {
    it("maps known status codes to actionable messages", () => {
        expect(normalizeIngestError(new ApiError("x", 503))).toContain(
            "INGEST_REPO_BASE_PATH",
        );
        expect(normalizeIngestError(new ApiError("x", 403))).toContain(
            "outside",
        );
        expect(normalizeIngestError(new ApiError("x", 404))).toContain(
            "does not exist",
        );
        expect(normalizeIngestError(new ApiError("x", 400))).toContain(
            "Invalid request payload",
        );
    });

    it("falls back to generic messages for unknown errors", () => {
        expect(normalizeIngestError(new Error("boom"))).toBe("boom");
        expect(normalizeIngestError("weird")).toBe("Unexpected ingest error.");
    });
});
