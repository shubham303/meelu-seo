
export const DEFAULT_MAX_ROWS = 20000;

const DELIMITERS = [",", ";", "\t", "|"] as const;

export interface ParsedCsv {
  headers: string[];
  rows: string[][];
  delimiter: string;
  truncated: boolean;
  totalRows: number;
}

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

export function parseCsv(input: string, maxRows = DEFAULT_MAX_ROWS): ParsedCsv {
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

export function toCsv(headers: string[], rows: unknown[][]): string {
  return [headers, ...rows].map((row) => row.map(cell).join(",")).join("\r\n");
}

export function fileStem(prefix: string, name: string): string {
  const base = name.replace(/\.[^.]+$/, "").replace(/[^a-z0-9]+/gi, "-").toLowerCase();
  return `${prefix}-${base.replace(/^-+|-+$/g, "") || "data"}`;
}
