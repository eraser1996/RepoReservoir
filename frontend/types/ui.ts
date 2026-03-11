export type AsyncStatus = "idle" | "loading" | "success" | "error";

export type AsyncState<T> = {
    status: AsyncStatus;
    data: T | null;
    error: string | null;
    attempts: number;
    lastUpdatedAt: number | null;
};
