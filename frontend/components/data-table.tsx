"use client";

import {
    flexRender,
    getCoreRowModel,
    getFilteredRowModel,
    getSortedRowModel,
    type ColumnDef,
    type SortingState,
    useReactTable,
} from "@tanstack/react-table";
import { useMemo, useState, useEffect } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { IconSortAsc, IconSortDesc, IconSort } from "@/components/icons";

type DataTableProps<T extends object> = {
    columns: ColumnDef<T>[];
    data: T[];
    searchPlaceholder: string;
    searchField: keyof T;
    urlStateKey?: string;
};

function parseSorting(value: string | null): SortingState {
    if (!value) {
        return [];
    }

    const [id, direction] = value.split(":");
    if (!id) {
        return [];
    }

    return [{ id, desc: direction === "desc" }];
}

function encodeSorting(sorting: SortingState): string {
    if (sorting.length === 0) {
        return "";
    }

    const first = sorting[0];
    return `${first.id}:${first.desc ? "desc" : "asc"}`;
}

export function DataTable<T extends object>({
    columns,
    data,
    searchPlaceholder,
    searchField,
    urlStateKey,
}: DataTableProps<T>): React.JSX.Element {
    const router = useRouter();
    const pathname = usePathname();
    const searchParams = useSearchParams();
    const filterParam = urlStateKey ? `${urlStateKey}q` : "";
    const sortParam = urlStateKey ? `${urlStateKey}s` : "";

    const [sorting, setSorting] = useState<SortingState>(() =>
        urlStateKey ? parseSorting(searchParams.get(sortParam)) : [],
    );
    const [filter, setFilter] = useState(() =>
        urlStateKey ? (searchParams.get(filterParam) ?? "") : "",
    );

    useEffect(() => {
        if (!urlStateKey) {
            return;
        }

        const nextFilter = searchParams.get(filterParam) ?? "";
        const nextSorting = parseSorting(searchParams.get(sortParam));
        const currentSorting = encodeSorting(sorting);
        const syncedSorting = encodeSorting(nextSorting);

        if (nextFilter !== filter) {
            setFilter(nextFilter);
        }
        if (currentSorting !== syncedSorting) {
            setSorting(nextSorting);
        }
    }, [filter, filterParam, searchParams, sortParam, sorting, urlStateKey]);

    useEffect(() => {
        if (!urlStateKey) {
            return;
        }

        const nextParams = new URLSearchParams(searchParams.toString());
        const sortValue = encodeSorting(sorting);

        if (filter.trim()) {
            nextParams.set(filterParam, filter);
        } else {
            nextParams.delete(filterParam);
        }

        if (sortValue) {
            nextParams.set(sortParam, sortValue);
        } else {
            nextParams.delete(sortParam);
        }

        const nextQuery = nextParams.toString();
        const currentQuery = searchParams.toString();
        if (nextQuery !== currentQuery) {
            router.replace(nextQuery ? `${pathname}?${nextQuery}` : pathname, {
                scroll: false,
            });
        }
    }, [
        filter,
        filterParam,
        pathname,
        router,
        searchParams,
        sortParam,
        sorting,
        urlStateKey,
    ]);

    const filteredData = useMemo(() => {
        if (!filter.trim()) {
            return data;
        }

        return data.filter((row) => {
            const value = row[searchField];
            return String(value ?? "")
                .toLowerCase()
                .includes(filter.toLowerCase());
        });
    }, [data, filter, searchField]);

    const table = useReactTable({
        columns,
        data: filteredData,
        onSortingChange: setSorting,
        state: { sorting },
        getCoreRowModel: getCoreRowModel(),
        getSortedRowModel: getSortedRowModel(),
        getFilteredRowModel: getFilteredRowModel(),
    });

    return (
        <div className="space-y-3">
            <input
                value={filter}
                onChange={(event) => setFilter(event.target.value)}
                placeholder={searchPlaceholder}
                aria-label={searchPlaceholder}
                className="w-full rounded-xl glass border-[var(--glass-border)] px-3 py-2 text-sm text-[var(--color-ink)] placeholder:text-[var(--color-ink-muted)] outline-none ring-offset-2 transition-all duration-[var(--motion-fast)] focus:ring-2 focus:ring-[var(--color-accent)]/30 focus:shadow-[0_0_0_1px_var(--color-accent)]"
            />
            <table className="w-full min-w-[640px] border-separate border-spacing-0 text-left text-sm">
                <thead>
                    {table.getHeaderGroups().map((headerGroup) => (
                        <tr key={headerGroup.id}>
                            {headerGroup.headers.map((header) => {
                                const sorted = header.column.getIsSorted();
                                return (
                                    <th
                                        key={header.id}
                                        onClick={header.column.getToggleSortingHandler()}
                                        className={`cursor-pointer select-none border-b border-[var(--glass-border)] bg-[var(--glass-bg)] px-3 py-2.5 text-[11px] font-semibold uppercase tracking-[0.1em] transition-colors duration-[var(--motion-fast)] first:rounded-tl-md last:rounded-tr-md hover:bg-[color-mix(in_srgb,var(--color-accent)_10%,var(--glass-bg))] ${
                                            sorted
                                                ? "text-[var(--color-ink)]"
                                                : "text-[var(--color-ink-muted)]"
                                        }`}>
                                        <span className="inline-flex items-center gap-1.5">
                                            {flexRender(
                                                header.column.columnDef.header,
                                                header.getContext(),
                                            )}
                                            {sorted === "asc" ? (
                                                <IconSortAsc
                                                    size={11}
                                                    className="shrink-0 text-[var(--color-accent)]"
                                                />
                                            ) : sorted === "desc" ? (
                                                <IconSortDesc
                                                    size={11}
                                                    className="shrink-0 text-[var(--color-accent)]"
                                                />
                                            ) : (
                                                <IconSort
                                                    size={11}
                                                    className="shrink-0 opacity-30"
                                                />
                                            )}
                                        </span>
                                    </th>
                                );
                            })}
                        </tr>
                    ))}
                </thead>
                <tbody>
                    {table.getRowModel().rows.map((row, idx) => (
                        <tr
                            key={row.id}
                            className={`transition-colors duration-[var(--motion-fast)] hover:bg-[color-mix(in_srgb,var(--color-accent)_8%,var(--glass-bg))] ${
                                idx % 2 === 0
                                    ? "bg-[var(--glass-bg)]"
                                    : "bg-[var(--glass-bg)]/60"
                            }`}>
                            {row.getVisibleCells().map((cell) => (
                                <td
                                    key={cell.id}
                                    className="px-3 py-2 align-top text-[13px] leading-5 text-[var(--color-ink)]">
                                    {flexRender(
                                        cell.column.columnDef.cell,
                                        cell.getContext(),
                                    )}
                                </td>
                            ))}
                        </tr>
                    ))}
                    {table.getRowModel().rows.length === 0 ? (
                        <tr>
                            <td
                                colSpan={columns.length}
                                className="px-3 py-10 text-center text-sm text-[var(--color-ink-muted)]">
                                No rows found.
                            </td>
                        </tr>
                    ) : null}
                </tbody>
            </table>
        </div>
    );
}
