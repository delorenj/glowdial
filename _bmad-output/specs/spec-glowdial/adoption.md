# Glowdial adoption and experiment-review plan

Adopt the single-child, parent-controlled TV pattern for this product; add no profiles, viewing timers or schedules. This plan reconciles earlier private planning, accepted ownership and the evidence requested for an independent experiment-plan review. It does not start experiments, approve feasibility or clear playback, device or release gates.

## Planning baseline

Read the complete product contract together:
- [Product specification](SPEC.md): capabilities and fixed scope.
- [Control contract](control-contract.md): SQLite authority, parent mutations, OFF and recovery.
- [Feasibility and research gates](feasibility.md): unresolved player/policy, device and notification gates.

These three sanitized documents were independently compared with earlier private planning; the review confirmed the restored preference for the existing private ntfy service. This establishes a reviewed planning contract, not platform permission, an experiment verdict or runtime proof. Historical ownership and intake instructions in research are context; accepted ownership below and current project coordination govern. The [handoff](../../../HANDOFF.md) gives the roadmap.

## Accepted ownership and release boundary

The Glowdial product owner has accepted accountability for the TV shell and application source, policy/control service, authenticated parent UI, durable decisions and policy-evidence coordination. This product placement supersedes earlier interim source placement. Acceptance is not permission to change a device or evidence that the design works.

The Mobile Deploy Hub owner has accepted eventual Android release integration and missing shared TV-device support, not the Glowdial application or control source. The hub reports shared Android build/release and ADB install/readback for phone and automotive targets, but no Glowdial app policy entry or declared TV target. Generic Android support is not verified Android TV or Fire TV support. Package/signing identity, distribution route, TV launcher/remote behavior and physical compatibility remain unverified. A bounded release-owner intake follows an actual source/target handoff; this is not release readiness.

## Reconciliation to carry into review

1. **Navigation coverage:** casting and remote shortcuts are explicit requirements, alongside initial launch, autoplay/next, related/recommendations, links and external or deep links, playlists, Shorts, live, revocation and OFF. For every route record **enforced**, **demonstrably unavailable**, **failed** or **untested** within the claimed boundary. Untested is not a pass; a pause after playback begins is not pre-play control.
2. **Notification detail — unresolved:** the parent asks for channel/video identity in notifications; the control contract specifies a generic private push with details in the authenticated UI. The recommendation is a generic private wakeup and complete identity on the authenticated request page, but this is not an accepted disposition. Preserve both requirements for a product/privacy decision; do not silently approve the recommendation.
3. **Timing and offline behavior:** the proposed 30-second authenticated ON freshness lease is neither measured nor parent-agreed. It is a communications-safety bound, not a viewing timer. Measure connected intent commit and TV/video/audio-stop acknowledgement separately. Disconnected OFF cannot be instantaneous.
4. **Evidence:** requirements and historical previews are not prototype results, YouTube protection or device-wide containment. No runtime prototype or experiment was executed for the adoption. A completed planning handoff is not a running implementation.

## Proposed bounded fixture control-loop prototype

A disposable host control service and SQLite database, a disposable Android TV emulator shell and a phone-sized authenticated parent web UI form the proposed experiment boundary. This is not an existing working app and requires independent review of the exact boundary before mutating prototype work. Label every catalog entry, identity and media clip **FIXTURE**; fixture channel IDs do not establish YouTube identity validation.

| Planned check | Required evidence, not yet produced |
| --- | --- |
| Select the same unknown channel twice | Zero player, preview and audio loads; one durable pending request; one bounded stub notification; denial blocks later selections without repeated alerts. |
| Parent approve/deny | Authenticated explicit POST, authorization and CSRF checks; whole-channel scope disclosed; unauthenticated, GET, duplicate and stale actions cannot mutate policy. |
| Durable authority | Transactional SQLite decisions, OFF and revision readback after service and shell restart; clock-only startup until fresh authenticated state. |
| Managed OFF and revocation | Approved fixture media stops video **and audio**, clock appears, parent control remains; record intent commit and shell acknowledgement separately. |
| No implicit restart | ON, approval, late notifications and reconnect do not auto-resume; a fresh allowed selection is necessary. |
| Partition and replay | Delayed/reordered events and expired freshness lease fail closed; record monotonic deadlines, observed stop bounds, failures and limits. |

Use local stub notification evidence first, not real private-topic delivery. Do not contact YouTube, a household device or a production service merely to fill this matrix. Actual private delivery and real supported playback require their own reviewed boundary. The local display clock adds no recurring infrastructure clock. Fixture outcomes prove only the tested control design, not real playback enforcement or physical containment.

## Open gates for independent review

Independently review the exact experiments, evidence and stop rules before mutating prototype work. Adoption is not approval of those experiments.

- Determine applicable YouTube child-directed classification, notices, privacy and data retention, any required approvals, and lawful durability of parent preferences versus API metadata refresh/deletion.
- Compare the native YouTube Kids approved-content baseline against child request/ding and global clock switch; do not invent an approval-management API.
- Establish permitted official player control **before any** unverified playback, including cast, shortcuts and outbound paths. A route requiring prohibited player, advertising, UI, DRM or service-access interference fails; no bypass is an alternative.
- Verify existing private ntfy ACLs, encrypted transport, topic exposure, expiry and actual delivery to the parent Android phone. Do not put credentials in action URLs or use unauthenticated approval links.
- Prove authenticated, replay-safe parent actions; resolve notification detail; measure connected OFF latency and agree fail-closed offline behavior.

If a compliant player route cannot be established, stop dependent real-player work rather than quietly substitute unrestricted YouTube. A permitted fixture result does not clear the player or policy gates.

## Physical target, authority, rollback and recovery

The exact target TV, model, OS, serial and current connection are unconfirmed. No other household device is an assumed fixture. Historical device entries are discovery leads only; do not hardcode addresses or connect under this plan.

Before any physical experiment, record and obtain the relevant owner's action-specific authorization for:
1. The exact identified fixture, owning person, permitted actions and experiment duration.
2. Baseline package/version, default launcher, settings and state to preserve, a non-destructive experiment and explicit abort triggers.
3. An independent owner-controlled exit and access path usable if the app, network or backend fails; identify the recovery executor and required existing access.
4. Exact restoration of the prior default launcher/settings and supported in-place package recovery that preserves data. Exercise recovery on an authorized reversible environment before enabling containment; record the result, not just commands.

Reset, device-owner enrollment, root, production launcher replacement, accessibility guards and uninstall prevention require separate explicit authority and are not authorized here. Stop on unexpected identity, lost recovery or uncertain outcome. If supported containment needs an unavailable or prohibited action, report the blocker rather than widen privileges or substitute a household TV.

## Verification boundary and next action

Independent comparison and public-safety review cover the earlier three-document planning baseline; accepted source/control and release-owner responsibilities are coordination outcomes, not runtime proof. The present reconciled plan still requires independent review. No application, device, audio or notification tests were run for adoption. Documentation reachability, even when checked, is not substantive policy approval or platform-behavior verification.

Next, have an independent reviewer assess this baseline, the proposed fixture matrix, exact experimental boundaries, stop rules and unresolved questions before any prototype mutation. Target confirmation, real playback, physical experiments and mobile release remain separate gates. A later real-feasibility/build-boundary verdict must distinguish actual permitted policy/player evidence with separately authorized device clearance from an explicit source-only restriction while device proof remains pending; physical proof is not a prerequisite for host-only work. Source-only planning or a reviewed fixture scope must not be described as deployed protection.
