"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import type { AsyncState } from "@/types/ui";

export function useAsyncResource<T>(
    loader: () => Promise<T>,
): AsyncState<T> & { refresh: () => Promise<void> } {
    const loaderRef = useRef(loader);
    const [state, setState] = useState<AsyncState<T>>({
        status: "idle",
        data: null,
        error: null,
        attempts: 0,
        lastUpdatedAt: null,
    });

    useEffect(() => {
        loaderRef.current = loader;
    }, [loader]);

    const refresh = useCallback(async () => {
        setState((current) => ({
            status: "loading",
            data: current.data,
            error: null,
            attempts: current.attempts + 1,
            lastUpdatedAt: current.lastUpdatedAt,
        }));

        try {
            const data = await loaderRef.current();
            setState((current) => ({
                status: "success",
                data,
                error: null,
                attempts: current.attempts,
                lastUpdatedAt: Date.now(),
            }));
        } catch (error) {
            setState((current) => ({
                status: "error",
                data: current.data,
                error:
                    error instanceof Error
                        ? error.message
                        : "Failed to load data",
                attempts: current.attempts,
                lastUpdatedAt: current.lastUpdatedAt,
            }));
        }
    }, []);

    useEffect(() => {
        void refresh();
    }, [refresh]);

    return { ...state, refresh };
}
