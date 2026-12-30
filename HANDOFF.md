# Glowdial handoff and roadmap

## Status and ownership

Glowdial is an unbuilt single-household concept, not a released safety product. The three files in `_bmad-output/specs/spec-glowdial/` form the canonical product planning contract. Their sanitized content was independently compared with earlier private planning; that review did not approve feasibility, implementation or deployment. The [adoption and experiment-review plan](_bmad-output/specs/spec-glowdial/adoption.md) carries the full reconciliation and proposed evidence. Do not invent a PRD, architecture approval, implementation, permissions or passed feasibility gates.

The Glowdial product owner has accepted accountability for the TV shell/application, policy/control service, authenticated parent UI, durable decisions and policy-evidence coordination, superseding earlier interim source placement. The mobile release integration owner has accepted eventual Android release integration and shared TV-device gaps; this is not acceptance of application or control source, and TV support remains unproven. Mobile versions, if later authorized, use that owner's supported release process.

## Scope and invariants

A child selects videos from parent-approved canonical channels. Unknown and denied channels never load a player or preview; approval applies to a whole channel and future uploads, with clear parent disclosure. Each video, including subsequent navigation, needs verified current canonical channel identity before playback. One local SQLite authority stores transactional channel decisions, request state, global ON/OFF and monotonic revisions. Requests are deduplicated; stale, duplicate or reordered parent actions cannot undo newer authority. Phone mutations use authenticated POST, authorization and CSRF protection. Generic private notifications are wakeups and never link-only mutations.

Connected manual OFF stops managed video and audio and shows a clock without cutting the control channel; commit and TV acknowledgement are distinct. Offline or stale state fails closed on the agreed lease bound; the proposed 30-second lease is a communications-safety bound, not a viewing timer. Restart starts at the clock and no approval, reconnect or ON auto-resumes playback. One household, no multiple child profiles, viewing timers or schedules.

## Gate order and work boundaries

1. The sanitized three-document baseline has been independently compared with earlier private planning. The fixture experiment plan was independently approved on 2026-12-30 for building the disposable fixture and running E1–E8 only; the [plan](_bmad-output/specs/spec-glowdial/adoption.md#verification-boundary-and-next-action) names the exact version. Changing its rules, boundary or required evidence needs a new review. Review each prospective public change and its reachable Git history for secrets, private paths and household identifiers before publication.
2. Project source/control ownership and eventual release-integration ownership have been accepted as described above. Keep implementation within independently reviewed boundaries and use the supported lifecycle rather than manually claiming work; ownership acceptance does not clear feasibility.
3. Compare the documented native YouTube Kids approved-only baseline with the bespoke request; no invented management API. Resolve child-directed policy, search/player rules, data retention and any required permissions. Use only official documented surfaces. No DRM, advertising, stream extraction or feature bypass.
4. Independently prove permitted pre-play control for every route, with failure recorded as a stop condition; no post-start pause as substitute. Fixture-only state/clock/phone work may validate the control contract but is not evidence of YouTube protection.
5. Separately authorize a non-destructive device-specific spike; actual target, Home/Settings and remote-key behavior, owner recovery, device-owner enrollment and disruption remain unproven. No physical TV, ADB, install, reset, root, lockdown, network change or deployment is authorized now.
6. Verify real private notification authentication/delivery and measure connected OFF acknowledgment and disconnected lease enforcement. Approval and toggles never cause auto-play. Only after all gates pass and further authorization is granted should actual deployment be planned.

No paid vendor tests or new recurring infrastructure are authorized by this handoff. Record actual outcomes and blockers, not proposed behavior as executed proof.
