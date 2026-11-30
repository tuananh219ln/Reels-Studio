"use client";

import type { ColumnType } from "antd/es/table";
import type { HTMLAttributes } from "react";
import { useState } from "react";
import { useStoredChoice } from "@/lib/storedChoice";

/** The narrowest a column is dragged to when it names no minimum of its own. */
const MIN_WIDTH = 60;

type Widths = Record<string, number>;

/** What a header cell needs to be dragged (ResizableTitle). */
export type ColumnResize = {
  key: string;
  width: number;
  onResize: (width: number, done: boolean) => void;
};

export type SizedColumn<T> = ColumnType<T> & { key: string; width: number };

/** The widths kept in the browser; anything that is not a number per column reads as nothing kept. */
function parseWidths(stored: string): Widths {
  try {
    const saved: unknown = JSON.parse(stored);
    if (typeof saved !== "object" || saved === null) return {};
    return Object.fromEntries(Object.entries(saved).filter((one): one is [string, number] => Number.isFinite(one[1])));
  } catch {
    return {};
  }
}

/**
 * Table columns the member widens or narrows by dragging the right edge of a header; the widths are kept in this
 * browser under `storageKey`. `columns` go to a Table with `components={{ header: { cell: ResizableTitle } }}`,
 * `tableLayout="fixed"` and `scroll={{ x: totalWidth }}`. A column named in `locked` keeps its width; `extraWidth` is
 * what the table draws beside the columns (the checkboxes).
 */
export function useResizableColumns<T>(
  base: SizedColumn<T>[],
  storageKey: string,
  { min = {}, locked = [], extraWidth = 0 }: { min?: Widths; locked?: string[]; extraWidth?: number } = {},
) {
  const [stored, store] = useStoredChoice<string>(storageKey, "");
  // This visit's widths: they follow the drag, and still hold when the browser refuses storage.
  const [chosen, setChosen] = useState<Widths | null>(null);
  const widths = chosen ?? parseWidths(stored);
  const least = (key: string) => min[key] ?? MIN_WIDTH;

  const columns = base.map((column): SizedColumn<T> => {
    const { key } = column;
    if (locked.includes(key)) return column;
    const width = Math.max(widths[key] ?? column.width, least(key));
    const resize: ColumnResize = {
      key,
      width,
      onResize: (next, done) => {
        const all = { ...widths, [key]: Math.max(least(key), Math.round(next)) };
        setChosen(all);
        if (done) store(JSON.stringify(all));
      },
    };
    return { ...column, width, onHeaderCell: () => ({ resize }) as HTMLAttributes<HTMLElement> };
  });

  function reset() {
    setChosen({});
    try {
      window.localStorage.removeItem(storageKey);
    } catch {
      // Nothing was kept; this visit is back to the defaults all the same.
    }
  }

  return {
    columns,
    totalWidth: columns.reduce((sum, column) => sum + column.width, extraWidth),
    /** Some column is not at its default width. */
    resized: columns.some((column, index) => column.width !== base[index].width),
    reset,
  };
}
