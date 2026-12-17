const MAX_FILE_BYTES = 2_000_000;

export type Source = "fen" | "lichess" | "pgn";

/** Tells a FEN, a link and a PGN apart. */
export function detect(text: string): Source {
  const trimmed = text.trim();
  if (/^(https?:\/\/)?(www\.)?lichess\.org\S*$/i.test(trimmed) || /^https?:\/\/\S+$/i.test(trimmed)) {
    return "lichess";
  }
  if (!trimmed.includes("\n") && /^[pnbrqk1-8]+(\/[pnbrqk1-8]+)+(\s|$)/i.test(trimmed)) return "fen";
  return "pgn";
}

export async function readText(file: File): Promise<string> {
  if (file.size > MAX_FILE_BYTES) throw new Error("This file is too large. The limit is 2 MB.");
  const bytes = await file.arrayBuffer();
  try {
    return new TextDecoder("utf-8", { fatal: true }).decode(bytes);
  } catch {
    // Older PGN files often use this encoding.
    return new TextDecoder("windows-1252").decode(bytes);
  }
}

export function download(name: string, text: string, type: string) {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
