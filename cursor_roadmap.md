# Internalize: Development Roadmap

## Next Up: Communication Pad
*The goal is a Notion-like writing pad that pulls excerpts, summaries, and concepts from many sources while a document stays open for reading. Writing follows that block model: arrows cross into the next block at the edge of the current one, and `[[` pulls another note in. The pad replaces Synthesis as the place a summary is dragged. A column of that pad's excerpts sits to its left, the way highlights sit to the right of a source. Open items in Phase 4a and 4b stay queued behind this. The whiteboard follows this pad. Relating across sources follows the whiteboard.*

- [x] **Pad tab:** A workspace surface for prose paragraphs. It saves as its own document and can sit beside the source you are reading. The writing hint sits on the last empty line; blank lines kept for space stay quiet and are saved.
- [x] **One workspace save:** The disk button writes the open pad, board, and synthesis, then stores the session: source, board, synthesis, pad, and layout. Load Workspace reopens that pad. The pad text still saves on its own as you write.
- [x] **Block arrows (Notion / Obsidian):** Up on the first line and Down on the last line move into the neighboring block. Inside a multi-line paragraph the arrows still move line by line. Tab and Shift+Tab keep moving between boxes. Enter on a selected embed inserts an empty paragraph after it, and before it when that embed is the first block. Backspace at the first character joins that line with the one above.
- [x] **Inline pull (`[[` and Ctrl+K):** Typing `[[` in the pad, or pressing Ctrl+K, opens a picker over titles and passage text. Up/Down move the highlight and Enter inserts, the same way Obsidian's link suggester does. The embed stores the node id, plus offsets when the hit is a span.
- [x] **Move a block (Alt+Shift+Up/Down):** The focused paragraph or embed moves up or down one place, the same gesture as Notion and Obsidian. The caret stays put. The hover drag handle stays deferred.
- [x] **Inspect an embed:** Double-click opens that passage in the Source Tree on the left and highlights it. Right-click offers Inspect as well. Navigate back returns focus to the embed and restores the source that was open before the jump.
- [x] **Rich text:** Bold, italic, and strike on a selection. A right-click menu and a bar at the top of the pad both apply them, so formatting does not depend on Ctrl+B, which toggles Cursor's sidebar. Paragraphs become editable text instead of plain boxes. A shortcut applies only when the page actually receives it.
- [ ] **Block drag handle:** A hover handle to reorder paragraphs and embeds. Deferred until pull-in feels fast.
- [ ] **Slash menu:** `/` for block actions. Deferred. `[[` stays the pull-in path.
- [x] **Deeper search window:** The picker expands into a window that filters by source, type, and density before inserting.
- [x] **Copy while reading, paste into the pad:** Copying a selection in the source, or an existing card, and pasting into the pad inserts the same kind of embed. A paste from outside the app stays ordinary text.
- [x] **Many sources in one pad:** Each embed keeps its own source. The pad is independent of whichever document is open in the reader.
- [x] **Drag a summary into the pad:** Drag an excerpt or summary from the Source Tree and drop it in the pad. It lands as a card of the passage, the same embed `[[` and paste insert. Right-click that card to make it an inline highlight, elide it, or summarize it. Elide opens that passage for shortening until Enter locks it. Up and Down move a line inside the passage while it is open. Choosing Elide again is how it opens once more. Summarize replaces the passage with a density-1 node and a SUMMARIZES link from that summary back to the highlight. This is the drop Synthesis accepts today; the pad is that drop target.
- [ ] **Summary versions:** Deferred. Changing an excerpt or a summary is a deliberate act. That act later stores a version of the summary.
- [x] **Excerpts of the pad:** To the left of the writing, list the exact units in that pad: excerpts, summaries, and elisions. Expand one to the full passage it came from. Double-click opens its source and highlights the span, the same jump as Inspect. Back returns to the pad.
- [ ] **Granular bibliography:** Deferred. Units is a granular bibliography and can collapse; whether it starts closed is still open. A column to its left lists the root sources connected to a source. Clicking a source filters the units to the highlights that come from it. That sources column collapses too.

## Then: Whiteboard
*Queued behind the Communication Pad. This is not the current build. The Creation pane is the pad, which replaces Synthesis as the drop target for summaries.*

- [x] **Import a doc map:** `scripts/import_doc_map.py` reads a feature tree kept beside its docs and lays it out as a board: features summarize their passages, and `REQUIRES` lines show what builds on what. Importing again keeps the links when the docs are edited. Built ahead of this phase, at the user's request.
- [ ] **Save a board back to its doc map:** Changes to a feature, its passages, or its links on the board are written to the map file, so the tree can be edited on either side.
- [ ] **Nest a card:** Drop a card inside another card on the board.
- [ ] **Draw a typed edge:** Connect two cards on the board with one of the existing relationship types. *(`REQUIRES` links already show as lines on a board.)*
- [ ] **Filter connections:** Show the board through one connection type at a time.
- [ ] **Drag into the pad:** Drag a cluster to the right and land it in the Communication Pad. A single card dragged from the Source Tree is the nearer drop, filed under the pad.

## Then: Relating Across Sources
*Queued behind the Communication Pad and the Whiteboard. This is not the current build. The goal is to show how two passages from different sources relate, find a passage that cuts against that reading, name the contextual difference, and turn the grouping into a message that still traces back to the sources. Storyboards and a conceptual video come first; the app integration follows those designs.*

- [ ] **Storyboard the positive pair:** Sketch prototype storyboards with Claude, then integrate the chosen one into the app. The supporting case is one excerpt from a source beside an excerpt or summary from another, shown as positively related. The sketches answer what that pairing looks like in the app.
- [ ] **Conceptual demo video:** In parallel with the storyboards, sketch the same story with simple boxes and highlights, without the product UI. One excerpt sits on each side; they group as a positive pair. The knowledge base is searched for a passage that negates that pairing. The nuanced, contextual differences are named. Those highlights become a message that links back, so the claim can be traced to the sources.
- [ ] **Candidate designs from the video:** Use the video to generate candidate designs, then integrate the chosen design into the app.

## Phase 1: Stabilization & Data Provenance (Immediate)
*The goal of this phase is to ensure the database perfectly reflects the user's visual actions and that text anchoring is bulletproof.*

- [x] **Fix Text Anchoring (DOM Offsets):** Persist `start_offset` / `end_offset` on excerpt nodes; selection create captures range offsets; highlight rendering prefers stored offsets with TOC-aware fallback for duplicates.
- [x] **Enforce True Provenance in `traceNodeLineage`:** Walk `SUMMARIZES` / `CONTAINS` via `ConnectionManager` (and resolve summaries downward to root excerpts). No DOM-indent provenance fallback.
- [x] **Legacy Offset Backfill:** `scripts/backfill_excerpt_offsets.py` dry-run / `--apply` fills missing offsets for L2 excerpts under each source.
- [x] **Re-anchor UX:** "Fix Highlight Position" (excerpt card menu) and "Fix Highlight for Active Excerpt" (source selection menu) rewrite offsets from the current Source Document selection.
- [ ] ~~**Database Edge Sync for Spatial Hierarchy (real-time Tab/drag):**~~ **Deferred by design.** Source Tree (sensemaking) and Synthesis (storytelling) stay separate; the Board explores alternate / lateral connections. Synthesis indent remains outline metadata.

## Phase 2: Workflow & UX Polish (Short-Term)
*The goal of this phase is to make the Sensemaking and Synthesis loops frictionless.*

- [x] **Chronological Source Tree Sorting:** Column 1 sorts by `start_offset` in source text (DOM highlight order as fallback). Column 2+ uses document-order keys via child excerpt offsets.
- [x] **Create Connection UX:** No auto-elevate of L2→L1 on SUMMARIZES; lightweight edge refresh (no full canvas remount) preserves scroll; source highlights only for density-2 excerpts.
- [x] **Persist prose `node_type`:** document-canvas returns `node_type`; Chapter/Part labels survive reload.
- [x] **Click source highlight → focus excerpt:** Clicking `.excerpt-highlight` activates the matching Source Tree card.
- [x] **Multi-Select Payload Upgrades:** Dragging a multi-selected group into Synthesis preserves relative tree-column indents; Connections List A/B accepts all IDs from the drag payload.
- [x] **"Summarize-in-Place" Edge Creation:** Synthesis / tree summarize flows create `SUMMARIZES` edges from the new summary to the child excerpt/node.
- [x] **`DEFINITION_OF` ontology + Connections:** Logical axis type for name→passage links; Connections dropdown loads it; distinct amber LeaderLine stroke (not hierarchy).
- [x] **Click-to-reveal topology:** Selecting a hub highlights `DEFINITION_OF` partners + `SUMMARIZES` children (and source spans); active connection mode includes those edges in lineage. Multi-summary visual “swath” deferred.
- [x] **Duplicate hub collapse:** Same `start_offset`/`end_offset` (or identical title/text) Concepts collapse to one Source Tree card; edges remap onto the canonical hub.
- [x] **Column 2+ document order:** Higher columns sort by hub/child `start_offset` (not created_at).
- [x] **Source Tree click priority:** Topology-first (definition + children + Active lines); own source scroll only when the hub has no partners. Focus/Board remain the deep neighborhood views.
- [x] **Connection line layering:** Lines render behind cards (`z-index`); default dim (0.15) with hover-focus brightening on incident edges.
- [x] **Workspace pin hotkeys:** Alt+1/2/3 pin Source / Board / Synthesis layouts; repeat the same key to cycle context-aware presets (Read, split, studio).
- [x] **Isolation Degree:** Isolate Off/1–4/All folds non-neighborhood cards; composes with taxonomy filters.

## Phase 3: Taxonomy & Filtering (Mid-Term)
*The goal of this phase is to utilize the new strict node typing (Excerpt, Summary, Concept, Chapter, Part) to empower navigation.*

- [x] **Taxonomy Filters:** Source Tree header filter (All / Excerpts / Summaries / Prose / Concepts) composes with Isolation Degree folding.
- [x] **Batch Type Reassignment:** Multi-select + context menu opens the type modal and `PUT /api/nodes` for each selected node.
- [x] **Visual Node Distinctions:** Chapter/Part/Section/Sub-section styling in the Synthesis outliner (aligned with Source Tree prose cues).

## Phase 4: Export & Advanced "Side-Quests" (Long-Term)
*The goal of this phase is to turn the synthesized graph into portable knowledge.*

- [ ] **Linear Document Export:** Build an export engine that traverses the Synthesis pane from top to bottom, reading the hierarchical structure, and exporting a clean, formatted Markdown document. *(Clipboard markdown export exists as a baseline.)*
- [ ] **Smart Import Parser:** Upgrade the copy/paste text ingestion engine. If a user pastes a bulleted list (like from OneNote), the parser should read the tab/spacing indents and automatically assign `Excerpt` to root bullets, `Summary` to indented bullets, and generate the proper hierarchical database edges immediately.
- [ ] **Graph Visualization (Flow View):** Covered by **Then: Whiteboard** — nest cards, draw typed edges, filter connections, and drag a cluster into the Communication Pad.

## Phase 4a: Synthesis Authoring (Near-Term)
*The goal of this phase is OneNote-style nested outlines in-app—before Smart Import or Matrix View.*

- [x] **Alt+3 guard:** Auto-open a Synthesis tab when Alt+3 is pressed with none open; status toast explains the action.
- [x] **Heading blocks:** Section headings as first-class `heading` blocks in Synthesis (toolbar + Ctrl+Alt+H); distinct blue styling in Edit and Read modes.
- [x] **Outline keyboard model:** Enter splits/creates sibling blocks; Tab/Shift+Tab indents; Backspace on empty block merges with previous.
- [x] **Inline insert composer:** Click between items to set insert position (green marker); composer and Heading button respect insert point.
- [x] **Synthesis table blocks:** Inline comparison tables in Synthesis (header row, add/remove rows & columns, per-cell colors). Plain text cells only; distinct from Phase 6 Matrix/Table View.
- [ ] **Read mode typography polish:** Nested list rendering in Read mode. *(Tables render in Read mode via table blocks.)*

## Phase 4b: Process as Table (Near-Term)
*The goal is a split-pane structuring session: select sub-spans from a large excerpt and assign them into a traceable comparison table — a dense summary without the excerpt→summarize→elide→drag grind.*

- [x] **Split-pane dialogue (MVP):** Right-click an excerpt → **Process as table** opens source excerpt (left) + editable grid (right). Select text, click a cell to assign; elide in-cell; **Add to Synthesis** inserts a table block with `cellRefs` traceability metadata.
- [ ] **Drag-to-cell assignment:** Drag a source selection onto a table cell (in addition to click-to-assign).
- [ ] **In-cell trace navigation:** Click a blue underlined cell to jump/highlight the linked sub-span in the source excerpt.
- [ ] **Model node from a table:** Committing a Process-as-table grid creates a density-1 Model in the Source Tree, a special summary. Its `blocks` hold the table and `cellRefs`. A `SUMMARIZES` edge points at the excerpt it was extracted from, and the card shows with the summaries. The pad labels that embed Model. **Add to Synthesis** remains until this lands.

## Phase 5: Continuous Core Tuning & Source Expansion (Track 1)
*The goal of this phase is to eliminate UI/UX friction in the core extraction loop and expand ingestion beyond raw text pasting.*

- [x] **Fluidity & Mode Switching:** Alt+1/2/3 workspace pins with repeat-to-cycle presets (Read, Source+Tree, split Board/Synthesis, Studio when both exist). Manual layout toggle remains available.
- [ ] **Web Ingestion:** Integrate a web-clipper (e.g., Mozilla Readability) to parse URLs into standard Document nodes natively within the Source Tab.
- [ ] **PDF Ingestion:** Implement `pdf.js` in the Source pane. Map PDF bounding boxes (X/Y coordinate space) to the existing `start_offset` / `end_offset` extraction engine to maintain perfect data provenance.
- [ ] **Continuous Ergonomics:** Refine the "Compressed Tree-View" for progressive summarization and ensure multi-select drag-and-drop mechanics remain responsive as graph size scales.

## Phase 6: Multi-Modal Sensemaking (Track 2)
*The goal of this phase is to break out of text-only nodes and allow users to map parallel histories, timelines, and quantitative data.*

- [ ] **Metadata Schema Expansion:** Update the `PUT /api/nodes` logic and "Change Node Type" modal to accept structural metadata properties: `date_start`, `date_end`, `location`, and `numeric_value`.
- [ ] **Timeline View:** Create a new workspace tab that plots nodes horizontally based on their `date` properties, automatically drawing lateral edges to show event causality.
- [ ] **Matrix/Table View:** Build a dynamic grid view where the Y-axis represents `location` (or entity) and the X-axis represents `time`, dropping connected summary nodes into the intersecting cells.
- [ ] **Quantitative Charting:** Introduce a Chart tab (using Chart.js or Recharts). Link excerpted numeric values to chart data points, allowing visual graphs (e.g., GDP, Deaths over time) to update dynamically when the underlying source excerpt is modified.

## Phase 7: The Multiplayer Horizon (Track 3)
*The goal of this phase is to transition the graph from a private PKM into a collaborative, crowdsourced sensemaking network.*

- [ ] **User & Role Authentication:** Nodes and edges gain a `user_id` and a role (e.g., verified MD, community contributor). Authorship is who made the highlight, summary, or pad. A later reader upvoting it, or re-referencing it, is a different person and a different act.
- [ ] **Reputation & Edge Weighting:** Implement a scoring system where connections validated by domain experts carry heavier mathematical weight, altering the visual gravity and layout of shared graph views.
- [ ] **Spoken Layer (Audio Integration):** Configure cloud storage (e.g., AWS S3) to host audio files. Link audio URLs to specific `node_id`s and build an in-app audio player.
- [ ] **Gamification Engine:** Create a ledger to track and display "contribution points" for users who narrate nodes or accurately map complex connections.

### Readwise Integration & Faceted Tag Filtering
*The goal is to treat Readwise as an upstream ingestion pipeline while solving its tag-intersection and provenance gaps inside Internalize.*

- [ ] **Readwise Sync / Ingestion:** Pull sources and highlights via the Readwise API (and Reader API where full text is available) into `Document` and `Excerpt` nodes connected by `type: 'hierarchy'` edges.
- [ ] **Tag Inheritance on Ingest:** Automatically propagate source-level tags down to child `Excerpt` nodes (preserving a distinction between `inherited` and `direct` tags).
- [ ] **Faceted Tag Sub-Filters:** When a user selects a tag to filter nodes, dynamically compute the intersecting set and display all co-occurring tags (with counts) as optional sub-filter chips to drill down with zero dead ends.
- [ ] **In-Line "Go to Source" Provenance:**
    - When full text is available (Reader articles/transcripts), compute `start_offset` / `end_offset` on ingest so `traceNodeLineage` can highlight and scroll directly to the excerpt in Pane 1.
    - When full text is unavailable (e.g., DRM Kindle books), store `source_url` / `location` metadata so "Go to Source" launches the external reference link.
