=== Page: Quantum Logical Framework
slug: quantum-logical-framework
synopsis: One conjecture, ZFA, and the closure-first account of space, time, matter and gravity.
group: Current Work

QLF begins with one conjecture: **Zero Free Action (ZFA)**. Every quantum event is an equal and opposite act of construction and destruction; no event gets free action from anywhere. Space, time, matter and gravity are read from the closures that result, not assumed as a background.

The program follows the three rules Jim learned from his father: only events happen, energy is inverse size, and everything waves like a clock. Local time is Kitada's; joint closures synchronize clocks; one action quantum belongs to a closure rather than a step; Planck-localized closures are priced out of ordinary matter; gravity is read from delay.

The results are machine-checked in Lean 4 with no `sorry`, with a combinatorial core inside RCA₀, and executable in Python. [[Origin Story]] follows the path from the three rules to the Planck scale; [[My Story]] gives the personal route. The repository records what is proved, what is a named bridge, and what is still open.

- [Quantum Logical Framework repository](https://github.com/rhovision-org/quantum-logical-framework)
- [Origin_Story.md](https://github.com/rhovision-org/quantum-logical-framework/blob/main/Origin_Story.md)
- [The QLF section of the portfolio](https://jimscarver.com/about/#qlf)

=== Page: QuantumOS
slug: quantumos
synopsis: Serverless peer-to-peer rooms where people and AI agents share a ZFA process space.
group: Current Work

QuantumOS is a serverless, peer-to-peer room for people and AI agents. A room is a shared ZFA process space: every identity, message, claim and unit of value is a capability token, and possession of the token is authorization. The ZFA kernel is Rust/WASM; WebRTC data channels carry the room; a small signaling server introduces peers.

Rooms carry chat, polls, estimates, trust-weighted governance, lemmas, consensus probes and Federated Wiki pages. Agents can join as full members — facilitator, scribe, skeptic — governed by the same liquid trust as the people.

The wiki pages you are reading are the same `{ title, story, journal }` JSON the room uses. A room can load this site with `/wiki import-site https://jimscarver.com/system/sitemap.json`; edits and forks stay in the room's Voices until they are proposed and merged.

- [Open a QuantumOS room](https://rhovision-org.github.io/quantum-os/)
- [QuantumOS repository](https://github.com/rhovision-org/quantum-os)
- [Room wiki documentation](https://github.com/rhovision-org/quantum-os/blob/main/docs/wiki.md)
- [The QuantumOS section of the portfolio](https://jimscarver.com/about/#quantumos)

=== Page: RhoGov
slug: rhogov
synopsis: Groups, liquid democracy, trust and councils over rholo's governance contracts.
group: Current Work

RhoGov is the governance UI for rholo: groups, liquid democracy, a web of trust with censure, multi-stakeholder councils, and inboxes. The facts live in the Inbox, Group and Issue contracts from quantum-os's rgov-core; the policy is computed by rholo's `rho:gov:*` natives; the browser holds the key and signs locally.

It runs serverless at [rhovision-org.github.io/rhogov](https://rhovision-org.github.io/rhogov/) and opens on the Rholang playground at `playground.rhobot.net`. A community is three contract addresses; an invite link carries the node and the addresses.

The same contracts are usable from a QuantumOS room through `/gov chain`. The current work is the shared path between the room and the browser, and the governance pages of this wiki.

- [RhoGov repository](https://github.com/rhovision-org/rhogov)
- [RhoGov user guide](https://github.com/rhovision-org/rhogov/blob/main/docs/user-guide.md)
- [The live app](https://rhovision-org.github.io/rhogov/)

=== Page: rholo
slug: rholo
synopsis: The RChain/Rho-calculus node in Rust behind the playground, testnet and history chains.
group: Current Work

rholo is the RChain/Rho-calculus node in Rust. It runs the playground, the testnet and the history snapshot; it provides the HTTP API, exploratory reads, deploy signing and the `rho:gov:*` natives that RhoGov and QuantumOS use.

The node's resource policy is explicit: a memory floor and a permit budget bound execution, while admission and production are reported separately. The playground is a one-validator dev chain; its contracts are the communities RhoGov reads.

Current work: keep the playground replayable and admission healthy, keep the testnet validators finalizing, and keep the browser clients honest about what the node is doing.

- [rholo repository](https://github.com/rhovision-org/rholo)
- [Testnet and playground documentation](https://github.com/rhovision-org/rholo/blob/dev/docs/src/node/testnet.md)

=== Page: Collective Intelligence
slug: collective-intelligence
synopsis: From EIES to QuantumOS: keeping plurality, trust and judgment in a group that thinks together.
group: Current Work

The through-line from EIES to QuantumOS is a single question: how can a group think together without a central server, and without flattening the differences that make the group smarter? Murray Turoff gave Jim the mission; EIES, WikiWorld, FreeTrust, DivvyDAO, CoLab, RChain and RhoGov were attempts; QuantumOS is the current one.

The design keeps plurality visible. A Federated Wiki page has one canonical version and as many forks as there are voices; a proposal merges a fork only after the room's rule is met. Trust is explicit, delegation is liquid, and AI agents join as members rather than as an oracle.

The same pattern appears in the physics: local clocks, joint closures, and a world assembled from events rather than a central grid. [[My Story]] traces the personal route; the [[Current Work]] pages trace the running code.

- [Collective Optimization](https://github.com/rhovision-org/quantum-os/blob/main/Collective_Optimization.md)
- [QuantumOS repository](https://github.com/rhovision-org/quantum-os)
- [RhoGov repository](https://github.com/rhovision-org/rhogov)
