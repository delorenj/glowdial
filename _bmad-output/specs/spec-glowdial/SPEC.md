---
id: SPEC-glowdial
companions:
  - control-contract.md
  - feasibility.md
sources: []
---

> **Canonical contract candidate.** This SPEC and its companions form the complete contract; live YouTube and hardware protection remain gated on feasibility. Sanitized from an existing private planning contract, pending independent comparison and review.

# Glowdial family access

## Why

Fix a child's experience; build the single-child parent-controlled TV pattern (belsky-doctrine). A parent needs channel-level choice and a phone-controlled clock-only state without relying on broad network blocking. YouTube Kids already offers approved channels, but its documented approved-only mode disables child search and does not establish the desired request-and-ding workflow.

## Capabilities

- **CAP-1**: A child chooses from a bounded catalog while only parent-approved channels play. An unknown selection holds without a preview stream and requests approval; a denied channel does not open a player; every selected or subsequent video is verified against its canonical channel before playback.
- **CAP-2**: A parent receives a private request and manages durable channel permissions on a phone. Authenticated allow or deny changes survive restart; pending is distinct from allow/deny/unknown, repeat denied selections do not spam, and stale or duplicate actions never override newer state.
- **CAP-3**: A parent manually switches viewing off and on while the TV remains a clock and remains controllable. Connected OFF stops app video and audio and displays the clock; disconnected operation fails closed by the freshness bound; ON or a late decision never auto-resumes.
- **CAP-4**: A parent can revoke a channel and safely manage or leave the kids interface. Revocation stops that channel and excludes its queued items; PIN-gated settings and an owner-controlled recovery path must be demonstrable on the chosen device.
- **CAP-5**: Establish a lawful, technically viable playback and device path before promising actual protection. A documented official-player and hardware spike must prove the feasibility gates or explicitly report a blocker; fixture-only demos are not YouTube enforcement.

## Constraints

- One child experience and one household; one local SQLite authority for decisions and events, authenticated encrypted TV and parent control, phone web/PWA preferred. Full semantics and offline limits are in control-contract.md.
- Real YouTube integration is blocked until child-directed policy, data retention and player containment are established; no player/link/ad suppression, scraping, bypass, stream extraction, or unapproved YouTube app modification.
- A normal app cannot guarantee Home/Settings or hardware-key containment. Device-owner lock task and target-specific enrollment are unproven and can require separately authorized disruptive provisioning. No hardware modifications, reset or lockdown in this planning task.
- No changes to existing DNS filtering or device configuration; discover the actual target, never hardcode an IP. Ownership and feasibility precede implementation.

## Non-goals

- Multiple child profiles, viewing timers, schedules, native phone build by default, ads SDK, invasive history, new cloud platform or recurring scheduled jobs.
- Unapproved root, accessibility backdoor, uninstall-prevention hack, DRM/signature circumvention, ad removal, or automatic real-device provisioning.

## Success signal

After feasibility is cleared, demonstrate one real permitted channel, an unknown request approved or denied from the parent phone, revocation, and connected OFF-to-silent-clock; show failures and reconnection remain fail-closed. Until then, a fake-fixture demo proves only the control design.

## Assumptions

Start with a proposed 30-second maximum authenticated ON lease, subject to measured feasibility and parent acceptance; this is a communications-safety bound, not a viewing timer.

## Open questions

- Which exact device is the target, and what non-destructive provisioning, key behavior and parent recovery are available? Determine in a later authorized spike, not as a prerequisite to fixture planning.
- Can policy-compliant official playback, complete pre-play channel gating, and durable SQLite decisions coexist, including child-directed obligations and API data refresh?
- Can the existing private ntfy service deliver timely notifications to the parent's Android phone securely? Prefer it only after verifying ACLs, encrypted transport, topic exposure, expiry and Android delivery; otherwise report it unavailable, not silently use a public topic. What owner and recovery method will operate it?
- What OFF acknowledgement latency and loss-of-connectivity lease bound are acceptable after measurement?
