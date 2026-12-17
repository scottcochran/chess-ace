/** The "Open in ACE" bookmark, and reading what it sends. */

import type { Game } from "./tree";

export const OPEN = "#open=";

/** What the bookmark found: a game's link, or a position with the moves around it. */
export type Shared = { link: string } | { fen: string; pgn: string };

/**
 * Runs on the Lichess page, as the text of a bookmark. It can't use anything from outside
 * itself. This is the only code that knows what Lichess pages look like.
 */
function sendToAce(ace: string) {
  const path = location.pathname;
  const send = (shared: Shared) => {
    const address = `${ace}/#open=${encodeURIComponent(JSON.stringify(shared))}`;
    if (!window.open(address)) alert("Allow pop-ups for this site to open ACE.");
  };
  if (!/^(www\.)?lichess\.org$/.test(location.hostname)) {
    alert("Open in ACE works on lichess.org pages.");
    return;
  }
  if (/^\/(analysis|study)(\/|$)/.test(path)) {
    const fields = [...document.querySelectorAll<HTMLInputElement>("input, textarea")];
    const texts = fields.map((field) => field.value.trim());
    const fen = texts.find((text) =>
      /^([pnbrqk1-8]+\/){7}[pnbrqk1-8]+ [wb] (-|[KQkq]+) (-|[a-h][36])( \d+ \d+)?$/i.test(text),
    );
    const pgn = texts.find((text) => /^(\[\w+ "|1\. ?[a-zO])/i.test(text)) ?? "";
    if (fen) send({ fen, pgn: pgn.length < 100_000 ? pgn : "" });
    else {
      alert(
        "ACE could not find the position on this page. Copy the FEN from Lichess, then paste it into ACE under Load / Export.",
      );
    }
    return;
  }
  // A player's own link has four more characters, which are private to them.
  const game = /^\/(\w{8})(\w{4})?(\/(white|black))?\/?$/.exec(path);
  if (game && !/^\/(training|practice|streamer|features|timeline)\b/.test(path)) {
    send({ link: `https://lichess.org/${game[1]}` });
  } else {
    alert("Open in ACE works on Lichess games, studies and the analysis board.");
  }
}

/** The address to save as a bookmark, which opens pages in the ACE at `ace`. */
export const bookmark = (ace: string) =>
  `javascript:${encodeURIComponent(`void (${sendToAce})(${JSON.stringify(ace)})`)}`;

/** Reads the part of the address after `#`. Any website could have written it. */
export function readShared(hash: string): Shared | null {
  try {
    const data = JSON.parse(decodeURIComponent(hash.slice(OPEN.length)));
    if (typeof data?.link === "string") return { link: data.link };
    if (typeof data?.fen === "string") {
      return { fen: data.fen, pgn: typeof data.pgn === "string" ? data.pgn : "" };
    }
  } catch {
    // Cut short or changed on the way.
  }
  return null;
}

/** The move that leads to a position, if the game has it. */
export function findPosition(game: Game, fen: string): number | undefined {
  // Programs differ on the en passant square and the move counter, so leave those out.
  const same = (text: string) => text.trim().split(/\s+/).slice(0, 3).join(" ");
  const fullMove = (text: string) => text.trim().split(/\s+/)[5];
  const matches = game.nodes.filter((node) => same(node.fen) === same(fen));
  // A position can be repeated.
  return (matches.find((node) => fullMove(node.fen) === fullMove(fen)) ?? matches[0])?.id;
}
