/**
 * A CSV reader and writer shared by every tool that takes a file upload.
 *
 * Nothing here touches the DOM or Node, so it runs in a browser, a worker or on
 * the server unchanged. Everything is synchronous: even a twenty-thousand-row
 * file parses in a few milliseconds, and a callback API would only add
 * ceremony.
 */

/** Default row cap. Past this the browser tab, not the parser, is the limit. */
export const DEFAULT_MAX_ROWS = 20000;

const DELIMITERS = [",", ";", "\t", "|"] as const;

export interface ParsedCsv {
  headers: string[];
  rows: string[][];
  /** The delimiter that was sniffed, for the "we read this as…" line. */
  delimiter: string;
  /** True when the file had more rows than the cap allowed. */
  truncated: boolean;
  /** Data rows in the file, before the cap and excluding the header. */
  totalRows: number;
}

/**
 * Pick the delimiter by counting candidates outside quoted fields on the first
 * few lines. Sniffing beats asking: exports from Google Sheets, Excel in a
 * European locale and most CRMs all disagree, and nobody wants a dropdown.
 */
function sniffDelimiter(sample: string): string {
  let best = ",";
  let bestScore = -1;

  for (const candidate of DELIMITERS) {
    let inQuotes = false;
    let count = 0;
    let lines = 0;

    for (let i = 0; i < sample.length && lines < 5; i += 1) {
      const char = sample[i];
      if (char === '"') {
        if (inQuotes && sample[i + 1] === '"') i += 1;
        else inQuotes = !inQuotes;
      } else if (!inQuotes && char === candidate) {
        count += 1;
      } else if (!inQuotes && char === "\n") {
        lines += 1;
      }
    }

    if (count > bestScore) {
      bestScore = count;
      best = candidate;
    }
  }

  return best;
}

/**
 * RFC 4180 parser. Handles quoted fields, escaped quotes, newlines inside
 * fields and all three line endings — real exports contain every one of them,
 * and a naive split on commas mangles the first cell that contains a comma.
 */
export function parseCsv(input: string, maxRows = DEFAULT_MAX_ROWS): ParsedCsv {
  // Excel prefixes its CSV exports with a byte-order mark.
  const text = input.replace(/^﻿/, "");
  const delimiter = sniffDelimiter(text.slice(0, 8000));

  const rows: string[][] = [];
  let field = "";
  let row: string[] = [];
  let inQuotes = false;
  let truncated = false;
  let totalRows = 0;

  const endField = () => {
    row.push(field);
    field = "";
  };

  const endRow = () => {
    endField();
    const empty = row.length === 1 && row[0].trim() === "";
    if (!empty) {
      totalRows += 1;
      if (rows.length <= maxRows) rows.push(row);
      else truncated = true;
    }
    row = [];
  };

  for (let i = 0; i < text.length; i += 1) {
    const char = text[i];

    if (inQuotes) {
      if (char === '"') {
        if (text[i + 1] === '"') {
          field += '"';
          i += 1;
        } else {
          inQuotes = false;
        }
      } else {
        field += char;
      }
      continue;
    }

    if (char === '"' && field.length === 0) {
      inQuotes = true;
    } else if (char === delimiter) {
      endField();
    } else if (char === "\r") {
      if (text[i + 1] === "\n") i += 1;
      endRow();
    } else if (char === "\n") {
      endRow();
    } else {
      field += char;
    }
  }

  if (field.length > 0 || row.length > 0) endRow();

  const headers = rows.shift() ?? [];
  if (rows.length > maxRows) {
    rows.length = maxRows;
    truncated = true;
  }

  return {
    headers: headers.map((header) => header.trim()),
    rows,
    delimiter,
    truncated,
    totalRows: Math.max(0, totalRows - 1),
  };
}

function cell(value: unknown): string {
  if (value === null || value === undefined) return "";
  const text = String(value);
  return /[",\n\r]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}

/** Build a CSV string. Always comma-delimited and CRLF, which Excel prefers. */
export function toCsv(headers: string[], rows: unknown[][]): string {
  return [headers, ...rows].map((row) => row.map(cell).join(",")).join("\r\n");
}

/** A filename stem from an uploaded file's name, safe on every platform. */
export function fileStem(prefix: string, name: string): string {
  const base = name.replace(/\.[^.]+$/, "").replace(/[^a-z0-9]+/gi, "-").toLowerCase();
  return `${prefix}-${base.replace(/^-+|-+$/g, "") || "data"}`;
}
