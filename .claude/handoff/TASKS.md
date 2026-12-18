# Task register — durable, permanent record

**Why this file exists:** the Claude Code session task list is **not file-backed**. A task
created with `TaskCreate` and never written here is gone at `/clear` or session end. This
file is the durable copy. Rehydrate the session list from it; never the reverse.

Started 2026-11-01 with tasks moved from the
[home-media-server](https://github.com/JasonSooter/home-media-server) register, which
deploys this server; each row names its old ID there. Code work for this server is tracked
here; hosting it (compose, Tailscale, secrets on the box) stays in home-media-server.

**Next ID: T-012**

---

## 🎯 Priority

None set (2026-12-18). home-media-server#227 (T-011 fix) is deployed and verified, and the blank-fix leftovers are deleted (T-010). Pick from the register.

---

## Register

| ID | Status | Subject | Detail |
|----|--------|---------|--------|
| T-001 | open | Tools for the remaining hand-scripted work | Two things were done by ad-hoc scripts and are still not reachable through the MCP: (a) bulk audio regeneration across a deck (today only per note: `update_note(..., regenerate_audio=True)`), (b) the empty-card sweep after clearing a gating field (`col.get_empty_cards()`). Same shape as two gaps already closed (`Test Spelling` default, `create_deck`). No work started. (Was home-media-server T-012.) 2026-12-16: bulk re-recording was done again by script for the blank-rule fix (see HANDOFF-2026-12-16-0744): build the server in-process (`server.build`) and `await mcp.call_tool("update_note", …)` with the container stopped. That reuses the tool exactly; measured ~100 notes/h, bottleneck the Wikimedia IPA throttle, not ElevenLabs. |
| T-002 | open | Berg/Zug/gelb final bursts still well below native after 24 takes | Parked pending Jason's listening verdict (T-003). Ruled out (measured): `language_code`, turbo v2.5, v3 (noise tail), stability/speed/style, vowel-initial carrier ("der Berg ist gemeint"), tail margin (burst is measured inside the slice). Not tried: targeted gain on the release region (DSP) — would push toward −9 dB but may sound artificial; needs a listen test before shipping. gelb's [p] is inherently weak even natively (native De-gelb −33.8 dB). (Was home-media-server T-035.) |
| T-003 | open | Get Jason's listen verdict on the new word audio | **Owner: Jason.** He listened to every word on 2026-09-24 but gave no verdict. Ask two things: (1) is the final [k]/[p]/[t] audible on der Berg, der Zug and gelb (the three weakest by the metric: −15.6, −18.6, −20.6 dB); (2) do the -ig words (wenig, billig and ruhig first; then Honig, Essig, Käfig, fertig, wichtig, lustig, richtig, König) end in [ç], not [k]? Judge only the bare -ig word: [ɡ] in *wichtige* etc. is correct. All fine → close this and T-002. Any weak stop → T-002 (release-region gain, A/B listen before shipping). Any -ig [k] → `update_note(note_id, regenerate_audio=True)` re-records it under the hiss check. (Was home-media-server T-039.) |
| T-004 | open | Stay in Python: make the code readable instead | **Decision 2026-09-26:** NOT porting to TypeScript. The server is built on `anki` (Anki's own Rust-backed library), which has no Node equivalent, and a reimplementation risks corrupting the collection. Instead: a module-by-module "how it works" section in `README.md` (checked 2026-11-01: none yet), plus plain-English comments on the densest parts (`tools/write.py` ~1.2k lines, `pronunciation.py`, `images.py`). (Was home-media-server T-047.) |
| T-005 | open | Make one image serve several people (per-instance configuration) | **Decided 2026-09-26:** host one anki-mcp per family member, each with its own collection, AnkiWeb account, OAuth login and public URL. This repo's part: per-instance config (data dir, port, public URL, secrets) via environment only; a voice/image budget per instance or shared (ElevenLabs cost); and the deck/card conventions made configurable where they are specific to Jason's deck. Running the instances (compose, Tailscale) is home-media-server's half. (Was part of home-media-server T-053.) |
| T-006 | open | Decide `AuthSettings.validate_token_resource` before mcp SDK 3.0 | Every server logs `MCPDeprecationWarning: AuthSettings.validate_token_resource is not set`. In mcp SDK 3.0 it defaults to True whenever `resource_server_url` is set. The providers already store and return the token's `resource` (pending login → authorization code → token store → refresh → `AccessToken(resource=...)`), so the open question is whether that stored value matches what the SDK will check. Verify that in all three repos together (anki-mcp, obsidian-mcp, ynab-mcp; the OAuth code is shared), then set the flag explicitly rather than inherit 3.0's default. No work started; checked 2026-11-01: not set anywhere. (Was home-media-server T-060.) |
| T-007 | blocked | Local (stdio) mode + Fly.io template | **Deferred by Jason 2026-09-26** ("skip that for now"). Serverless (Vercel, Lambda, Workers) doesn't fit either server as built: anki-mcp needs a persistent disk, a single writer and Anki's Rust-backed Python library; obsidian-mcp needs the vault on disk. The easiest paths for others: (1) stdio mode for Claude Desktop (a few lines each: both build an `MCPServer` and serve `streamable_http_app()`; stdio would serve the same server over stdio, and skips OAuth); (2) a Fly.io/Railway template with one volume and max 1 instance. A Workers version of obsidian-mcp would need a storage-API redesign; revisit during the TypeScript port. Applies to anki-mcp and obsidian-mcp. (Was home-media-server T-054.) |
| T-008 | done | Enforce the blank rule in `add_note` / `update_note` | Decided 2026-12-16 by Jason (nightly cloud task deleted). Move the rule (prototype: session scratch `blankrule.py`, recorded in HANDOFF-2026-12-16-0744) into the server with tests; refuse a failing `Example (blanked)` with the reason. Rule: with `Test Spelling` filled, swapping `___` for Word must give `Example (DE)` minus its [sound:] tag exactly; no blank glued to letters; no lowercase Word as the first blank of a sentence; no leak (case-insensitive stem match, umlauts folded) of any Word token elsewhere; multiple blanks only for a split multi-word Word. With `Test Spelling` empty: only the leak check, plus no article right before the blank when Word starts with der/die/das. Note: 92 notes in the collection fail by design (T-009); `update_note` must not refuse an edit to an existing failing note that leaves the example fields alone. Merged as anki-mcp#23 (`35cb4b0`), deployed 2026-12-16 by Renovate digest bump `543d6b7`; verified live: `add_note` refused a leaking sentence. |
| T-009 | done | 33 `blankfix::review` notes left (was 92) | 2026-12-16: 59 done and synced (55 with a bracketed hint in Word, 4 whose only problem was the sentence). Left: 9 attributive-only adjectives, 21 placeholders/pairs/lists/fixed word order (some should be split into two notes), 3 that would duplicate an existing Word once the bracket goes (`abschließen`, `anlegen`, `einrichten`: merge or keep). *(superseded: the original 92-note scope below.)* **Owner: Jason.** Search `tag:blankfix::review`. Word carries grammar hints/placeholders/slashes (`warten auf (+ Akk.)`, `Wo ist …?`, `der/die Erwachsene`), attributive-only adjectives (`jeweilig`, `bisherig`…), or unnatural fixed order (`aufpassen auf`), so no sentence can pass the swap test. Moving the hint into `Forms` makes most fixable; then rewrite the example and retag. List with reasons: `~/anki-blankfix/blankfix_review_notes.csv` (local, not in repo). 2026-12-18: the remaining 33 are done and synced (9 adjectives became phrases, e.g. `die umliegenden Stationen`; 7 sentence-only; 9 Words tidied; 4 pairs split and 1 list split into new notes: der Herausgeber, die Nummer, östlich, darauf, der siebte, der achte; 3 duplicates became collocations like `ein Konto einrichten`). Zero `blankfix::review` notes left. Originals and edits: `~/anki-blankfix/*round2*` (local). |
| T-010 | done | Delete blank-fix leftovers on the box | `~/blankfix-job/` (job script, plan, log, and a collection snapshot in `live/`) on the server; backups under the data dir's `backups/2026-12-14-pre-blankfix/` (keep until Jason is satisfied; the `window2` file may lack WAL writes, see traps). Ask before deleting. 2026-12-18: Jason approved; deleted `~/blankfix-job/` (14 MB) and `~/env-backups/anki/2026-12-14-pre-blankfix/` (15 MB; the backups were there, not under the data dir). |
| T-011 | done | `update_note` drops the sentence audio when the same sentence is resent | Found 2026-12-16. Sending `Example (DE)` with unchanged wording but without its `[sound:]` tag stores the plain text: `spoken_text` sees no change, so nothing is re-recorded and the existing tag is lost. Expected: keep the old tag when the spoken text is unchanged. Repair for an affected note: `regenerate_audio=True`. Needs a test through the real tool. 2026-12-18: fixed on branch `JasonSooter/keep-example-audio` (`keep_sound_tags`), test proven to fail without it. 2026-12-18: merged as anki-mcp#24 (`2122d27`, incl. the IPA-only fallback case from Copilot). Ship PR home-media-server#227 bumps the digest to `sha256:41a5b706…`; merged 2026-12-18 09:53 CET; deployed 09:57 CET by the auto-deployer (`9eef056`). Verified: box `anki-mcp` revision `2122d27`, healthy, `/healthz` ok, connector `search_notes` answers. |

---

## 📌 Standing facts that save re-derivation

- The OAuth code is shared by anki-mcp, obsidian-mcp and ynab-mcp: fix bugs in all three.
- Handoff store: only `TASKS.md` is committed (public repo); `HANDOFF-*.md` and `NEXT-SESSION-PROMPT.md` stay local and untracked. Decided 2026-12-16.
- The running server holds an exclusive lock: even a read-only sqlite open of `collection.anki2` fails while it runs. Offline work needs the container stopped. Verified 2026-12-14.
- In oauth mode a script cannot call the HTTP server without a login; instead stop the container and run a one-off `compose run --entrypoint python` that calls `server.build(config, worker, verifier)` and `mcp.call_tool(...)`. Verified 2026-12-15.

---

## ⚠️ False premises and method traps

- **Wrong:** copying `collection.anki2` after `docker compose stop` gives the current collection. **Actually:** the server does not reliably checkpoint the WAL on stop; recent writes can sit in `collection.anki2-wal`. Copy `collection.anki2*`. Found 2026-12-16 when a snapshot showed text written minutes earlier as old.
- **Wrong:** a "green" leak/blank check from another agent means the note is fine. **Actually:** the deleted nightly task tagged `ok` on notes with an EMPTY `Example (blanked)`. Re-check with code.
- **Wrong:** a helper agent given exact JSON copies it exactly. **Actually:** sonnet helpers retyped IPA/Forms and corrupted 4 of 89 notes (IPA stress marks, `einste`→`inste`, a dropped English line) and resent lines, which hit T-011. Always diff the server's returned fields against the plan afterwards (method in HANDOFF-2026-12-18-0931).
- **Wrong:** re-recording ~1,400 notes takes 1.5–4 h. **Actually:** ~13 h; every `fetch_pronunciation` hits the throttled Wiktionary IPA lookup first.

---

## 🗓️ Time-bound checks

- None.
