"use client";

import type { ThHTMLAttributes } from "react";
import { useRef } from "react";
import type { ColumnResize } from "@/lib/useResizableColumns";

/** A table's header cell with a handle on its right edge that drags the column's width (useResizableColumns); a cell
 * without `resize` is a plain one. */
export default function ResizableTitle({
  resize,
  children,
  style,
  ...rest
}: ThHTMLAttributes<HTMLTableCellElement> & { resize?: ColumnResize }) {
  // Where the drag started: the pointer's place and the column's width then.
  const from = useRef<{ x: number; width: number } | null>(null);
  if (!resize) {
    return (
      <th {...rest} style={style}>
        {children}
      </th>
    );
  }

  /** Ends the drag at `clientX`; without one (a cancelled pointer has no place) the column stays as it is. */
  function finish(clientX?: number) {
    const start = from.current;
    from.current = null;
    if (!start || !resize) return;
    const width = clientX === undefined ? resize.width : start.width + clientX - start.x;
    // A press that did not move keeps nothing.
    if (width !== start.width || resize.width !== start.width) resize.onResize(width, true);
  }

  return (
    <th {...rest} style={{ ...style, position: "relative" }}>
      {children}
      <span
        aria-hidden
        className="col-resize-handle"
        data-testid={`resize-${resize.key}`}
        onPointerDown={(event) => {
          if (event.button !== 0) return;
          // No text gets selected while dragging, and the header under the handle does not see the press.
          event.preventDefault();
          event.stopPropagation();
          event.currentTarget.setPointerCapture(event.pointerId);
          from.current = { x: event.clientX, width: resize.width };
        }}
        onPointerMove={(event) => {
          const start = from.current;
          if (start) resize.onResize(start.width + event.clientX - start.x, false);
        }}
        onPointerUp={(event) => finish(event.clientX)}
        onPointerCancel={() => finish()}
        onMouseDown={(event) => event.stopPropagation()}
        onClick={(event) => event.stopPropagation()}
      />
    </th>
  );
}
