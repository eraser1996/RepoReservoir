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
                className="w-full rounded-md border border-[var(--color-line)] bg-white px-3 py-2 text-sm outline-none ring-offset-2 focus:ring-2 focus:ring-[var(--color-accent)]"
            />
            <table className="w-full min-w-[640px] border-separate border-spacing-0 text-left text-sm">
                <thead>
                    {table.getHeaderGroups().map((headerGroup) => (
                        <tr key={headerGroup.id}>
                            {headerGroup.headers.map((header) => (
                                <th
                                    key={header.id}
                                    onClick={header.column.getToggleSortingHandler()}
                                    className="cursor-pointer border-b border-[var(--color-line)] bg-[var(--color-panel-soft)] px-3 py-2 font-semibold text-[var(--color-ink)]">
                                    {flexRender(
                                        header.column.columnDef.header,
                                        header.getContext(),
                                    )}
                                </th>
                            ))}
                        </tr>
                    ))}
                </thead>
                <tbody>
                    {table.getRowModel().rows.map((row) => (
                        <tr
                            key={row.id}
                            className="odd:bg-white even:bg-[var(--color-panel-soft)]">
                            {row.getVisibleCells().map((cell) => (
                                <td
                                    key={cell.id}
                                    className="px-3 py-2 align-top text-[var(--color-ink)]">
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
                                className="px-3 py-6 text-center text-[var(--color-ink-muted)]">
                                No rows found.
                            </td>
                        </tr>
                    ) : null}
                </tbody>
            </table>
        </div>
    );
}
