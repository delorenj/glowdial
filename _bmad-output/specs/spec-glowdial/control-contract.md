# Control contract

## Components and state

One backend owns a local SQLite database and is the authority for current global ON/OFF, monotonic state revision, parent channel decisions and request status. Parent decision states are **allow, deny, unknown**; pending is a separate deduplicated request keyed to the canonical channel. Persist state and monotonic revisions transactionally before publishing state-change events; replay/reconnect returns the current revision, not just missed notifications. The phone is a mobile web interface/PWA; no native phone app is assumed necessary. The TV maintains only the minimum validated state needed to render; do not treat an old cached ON as current.

- A canonical verified YouTube channel ID (`UC…`) is the authorization key, not a display name or handle. Resolve a selected video's actual channel via current authoritative metadata before loading it. Missing, mismatching, stale or unverified identity is **unknown and unplayable**. A lookalike name is never authority.
- An unknown channel/video may show bounded search-result **metadata**, subject to YouTube search rules, but opens no player and starts no preview/audio/stream. One pending request generates one bounded notification. While pending, further selections do not send repeated dings. A denied channel is blocked without repeated requests. An authenticated parent may explicitly revisit a decision.
- Parent approval is **whole channel**, including later uploads, clearly disclosed before approval. Do not imply individual-video approval or pre-vetting of future content. The approved decision does not by itself cause playback: the child must make a new selection once current ON and authorization are valid.
- Verify every video before playback, including next items, playlists, Shorts, live and deep links. On channel revocation stop its currently playing video and remove/skip its queued items; never play them on stale authorization. If a YouTube-provided player can navigate or play before the app can verify, the design fails its gate; do not hide controls, links, ads or overlays to force compliance.

## Phone, races and notification

Prefer the existing private ntfy service for a generic notification without child history or channel details on a verified private, access-controlled path to the parent's Android phone; no credentials or bearer tokens in notification/action URLs, no public topic with family data. Verify its actual ACLs, encrypted transport, topic exposure, expiry and Android delivery before relying on it; otherwise report it unavailable, not silently use a public topic or publish sensitive data. This preference is not proof of delivery. Notification can link to the authenticated parent UI, not contain an unauthenticated approve GET. Parent decisions and toggle changes require authenticated POST with CSRF protection and server-side authorization.

Use atomic conditional updates and idempotency keys/request IDs. The database checks request/channel revision and current authority before accepting a decision. Duplicate/replayed/stale actions cannot roll back a newer decision. A decision arriving after a newer denial is rejected unless the parent performs an explicit fresh decision; an approval arriving after OFF cannot start or resume a player. Switches and request actions cannot implicitly cause playback, including when ON is later restored. Push is a wakeup signal, never authority.

## OFF, delivery and recovery

- Connected OFF commits to SQLite, emits a realtime encrypted authenticated event, immediately stops the managed app's player **including audio**, clears active playback and shows clock. Parent UI distinguishes committed OFF from device acknowledgement; no claim of instantaneous remote stop when offline, asleep or crashed. ON only permits an explicit new authorized selection. OFF is not TV power off and must not sever the communication channel.
- Proposed fail-closed **30-second maximum ON freshness lease**: while playing, the device must have fresh authenticated current ON and authorization. On missed renewal, invalid session, unknown channel or disconnect, stop playback by the lease deadline and show clock. This is a protocol safety bound, not a viewing-duration limit. Test sustained events/leases, not recurring scheduled jobs; use a monotonic local deadline and bounded server freshness, test clock changes, delayed and reordered events. The proposed bound needs measured feasibility and parent agreement.
- On reboot, retain authoritative decisions and last OFF/ON in SQLite, but TV starts clock-only and cannot play until it has fresh authenticated current state and channel verification. Network failure does not fabricate approvals; stale ON cannot continue past lease. An isolated backend failure means clock, not a permissive cache.
- Parent PIN protects leaving kids mode and clock settings; define a secure owner-controlled recovery path and verify it on the actual deployment before lockdown. Normal app UI/PIN is not device-wide hardware-key security. Authorized dedicated-device containment and recovery are a later separate decision.

## Privacy and retention

Keep only request/decision/state information needed for operation and deletion; avoid watch-history tracking and advertising SDKs. YouTube data may have refresh/deletion requirements independent of a parent's durable preference: document and verify whether the retained canonical identifiers qualify for an exception, and refresh/delete applicable metadata within policy limits. If durable channel decisions cannot be retained lawfully and safely, stop and escalate instead of treating SQLite persistence as policy clearance.

## Acceptance examples

1. Unknown A selected twice: one pending request, one generic ding, zero player/preview loads. Parent denies; future selections remain denied and silent.
2. Approve A, select a video verified as A while ON, then revoke A: player and audio stop and queued A items are skipped. Same-name channel B and mismatched/unavailable channel lookup remain blocked.
3. While A plays, turn OFF on connected phone: commit and acknowledgement are separate; video/audio stop and clock appears. After ON, no automatic restart. During a partition, playback stops no later than the agreed lease deadline; late event/approval/replay cannot restart it.
4. Restart backend and TV with last state OFF and existing decisions: OFF and permissions persist, clock remains visible. Last state ON is not enough to autoplay or play without a fresh validated lease and selection.
5. Exercise parent PIN and recovery in an authorized test environment; do not assert Home/Settings containment absent separately demonstrated device-owner proof.
