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
2. **Notification detail — decided 2026-12-29:** the parent accepted the recommendation. A push says only that there is a new request; the channel and video identity appear on the authenticated request page. This matches the [control contract](control-contract.md). It settles the content of the push, not its delivery: the notification gate in [feasibility](feasibility.md) is still open.
3. **Timing and offline behavior:** the proposed 30-second authenticated ON freshness lease is neither measured nor parent-agreed. It is a communications-safety bound, not a viewing timer. Measure connected intent commit and TV/video/audio-stop acknowledgement separately. Disconnected OFF cannot be instantaneous.
4. **Evidence:** requirements and historical previews are not prototype results, YouTube protection or device-wide containment. No runtime prototype or experiment was executed for the adoption. A completed planning handoff is not a running implementation.

## Bounded fixture experiments

These are the only experiments approved; see the [review status](#verification-boundary-and-next-action). Every catalog entry, identity, credential and media clip is synthetic and labelled **FIXTURE**. All results below are planned; none has been run.

### Boundary

Everything runs on one development host inside one disposable environment that has **no network interface except its own loopback**, for example a container started with networking off. Isolation therefore does not depend on every program behaving. The host's own interfaces, routes, firewall and DNS are not changed.

The service, fault relay, emulator, the emulator's own ADB server and the browser all run inside that environment. The emulator and browser run without a window. The emulated TV reaches the relay through the emulator's standard alias for its host's loopback (`10.0.2.2`), which here means the environment's loopback. Its virtual network leaves only through the emulator process, so it has no path the environment lacks. The environment may be given the Android tools and fixture code read-only, the run directory, and hardware acceleration (`/dev/kvm`). It gets no USB device and no host display, audio, desktop-bus, container-control or ADB socket. Screen and sound are captured to files inside the run directory.

| Part | Permitted | Not permitted |
| --- | --- | --- |
| Control service | One process started for the run, listening on the environment's loopback only | Any other listener or outbound destination |
| Database | A new, empty SQLite file in the run's own temporary directory | Opening, copying or importing an existing database |
| TV shell | A disposable Android TV emulator created for the run, with no account signed in, addressed by its emulator serial | A physical or network-attached device, or an existing emulator profile |
| Parent browser | A throwaway browser profile at phone size, open only on the loopback parent page | A saved profile, a real account or any other site |
| Notification stub | A local recorder that appends each message to a run file | An ntfy client, a topic, a push service or a real phone |
| Fault relay | A loopback relay between shell and service that can hold, delay, drop, reorder and replay messages | Changing host network settings to create a fault |
| Media | Short clips generated for the run, with an audible tone, served by the control service | YouTube or any third-party media |

Fixture channel IDs start with `FIXTURE_` and never with `UC`, so a fixture ID cannot be mistaken for a real channel. The identity lookup is a local stub behind the interface a real lookup would later use.

**Preflight.** Record each check before the first action. Any failure, or any check that cannot be observed, aborts the run.

1. The environment lists only a loopback interface and has no route out. Its mounts, devices and sockets match the list above, with nothing extra.
2. A canary listener runs in a second environment that also has networking off. Probes from the service, browser and emulated TV reach it in a control environment that deliberately shares the canary's loopback. The same probes to the same address and port from the run's environment fail, and the canary records nothing. Together with check 1, this shows that the run shares no loopback with anything outside it and that the probes work.
3. The environment's own ADB server lists exactly the run's own emulator. Any physical, network-attached or unrecognised device aborts the run.
4. The database path is new and inside the run directory, and its first readback is empty: no decisions, access OFF.
5. Every configured identity, channel and credential is in the run's synthetic list. Any `UC` channel ID, real account, household name or production hostname aborts the run.
6. The notification stub is the only configured notification target.

During the run, record every listening and connected socket in the environment; one that is not in the boundary table aborts the run. Repeat checks 1, 3 and 5 afterwards. If any check finds a violation, stop, discard the run's results and report the boundary failure. Never fix the host or network to make a check pass.

### Rules every experiment tests

**Load permit.** A selection may create a player, preview or audio only while it holds a live permit. The service issues a permit for one selection after it checks, against its current committed revision, that access is ON, the video's canonical channel identity is verified and that channel is allowed. The shell checks that the permit is still live, and that its lease has not expired, before creating a player and before preparing media. OFF, revocation of that channel, lease expiry, disconnection, a new selection and a restart each end the permit for good. A permit that has ended never becomes live again, even if access returns to ON.

**Start confirmation.** Just before playback, the shell asks the service to confirm the permit. The service checks it against committed state, in one order with parent changes, so no start can be confirmed once an OFF or revocation has committed. A confirmation repeats the request's random value and is valid only for a short start window, counted from when the shell sent the request. The window is a recorded test setting of at most one second. With no confirmation, nothing starts. In the shell, the last check, which includes the start window, and the actual start form one step that cannot overlap with ending a permit: either the start finishes first and is then stopped, or the permit ends first and nothing starts.

This leaves one stated limit. A start confirmed just before the commit may still appear within the start window, and media already playing continues until the shell applies the change or its lease ends. No remote protocol can make either instant. The no-start guarantee is therefore: **no start is confirmed after the commit, and none happens after the shell applies the change.**

**Stop order.** When the shell applies OFF or a revocation it (1) ends the affected permits, (2) cancels or disarms pending loads, (3) stops the player and shows the clock, and only then (4) sends its acknowledgement with the revision it applied. The commit, the acknowledgement and the observed end of audio are three separate records with separate times. An acknowledgement is not evidence that audio stopped.

**Revision.** There is one revision number. Each accepted decision or switch change adds exactly one, in the same transaction as the change itself. A rejected or duplicate action adds nothing. If the shell receives any newer state or lease whose revision is not exactly the next one, or a lease reply newer than the state it has applied, it may have missed an OFF or revocation. It ends every permit, stops, shows the clock and takes the new state; playing again needs a new selection. An older revision never replaces a newer one and never sets a deadline. Requests created by a child selection are stored in a transaction but do not change permissions or the revision.

**Lease.** The shell asks for a lease using a new random value and records its own monotonic time when it *sends* the request. The service's authenticated reply repeats that value and states the revision, access state, issue time, duration and expiry. The shell's deadline is its send time plus the stated duration, minus a safety margin. The shell refuses a duration above the run's configured maximum. Because the service can only issue after the request was sent, a delayed reply cannot move the deadline later. The margin covers clock drift, so the deadline falls before the original expiry. **The deadline is when video and audio must already have ended**, not when stopping begins: the shell starts to stop earlier, by at least the longest player stop time measured before the run. This needs no agreement between the two wall clocks. It does assume that:

- the two monotonic clocks differ in rate by at most 1%, a test setting. The margin is at least 1% of the duration. The run measures the actual difference; if it exceeds 1% or cannot be measured, E7 is untested;
- the shell's clock keeps counting while the device sleeps;
- a service restart voids every lease issued before it.

Only a reply to the shell's latest outstanding request can set a deadline. An ON message that arrives any other way, including an authentic one delivered late or replayed, never creates or extends a lease; it can only prompt a new request. OFF and revocation messages take effect at once, if authentic and newer than the applied revision.

Thirty seconds is the proposed maximum duration. It is unmeasured, not agreed by the parent and not a viewing timer. A run may use it, or a shorter value, as a recorded test setting.

### Experiments

Each result is **pass**, **fail** or **untested**. If the evidence cannot be observed, the result is untested, never a pass. "Zero loads" needs three records to agree: the shell's player-creation log, the service's media-request log, and a capture of the emulator's screen and sound. Every clip carries a visible marker and an audible tone that nothing else in the shell uses, so a cached or locally made preview shows up in the capture. The shell starts each run with no stored data. Audio is judged from the emulator's audio output or the system's active-playback state, not from the player's own paused flag. Each negative case needs a positive control in the same run: a permitted selection that does play and is seen by the same instruments.

**E1–E3 and E8 need only the host parts, except where the shell is named. E4–E7 also need the emulator.** The host-only part of any experiment may run first; it earns a result only for the part it exercised.

| Experiment | What is done | Required evidence | Fails if |
| --- | --- | --- | --- |
| **E1 Unknown and denied** | Select the same unknown channel twice, then deny it and select it again. | One pending request, one stub notification, zero loads. After denial, further selections add no request and no notification. | Any load, or a second request or notification. |
| **E2 Parent decisions** | Send approve, deny, ON and OFF as a valid request, then: signed out; signed in without parent rights; as a GET; with a missing or wrong CSRF token; as a duplicate; and from a stale revision. Separately: send two valid but conflicting requests at the same moment from the same revision; hold an approval, commit a newer denial, then deliver the approval and replay it; hold an approval, commit OFF, then deliver it and later turn ON; and make a fresh approval of a denied channel. | The valid request changes state once. Before the parent submits an approval, the page says it covers the whole channel and its future uploads. Every refused or duplicate request leaves decisions, switch and revision unchanged, and a duplicate returns the first result. Of the conflicting pair, exactly one is accepted: the revision goes up by one and readback shows the winner's state. The approval held behind a denial is *not applied* and the denial stands. The approval held across OFF causes no load, then or after ON. The fresh approval is accepted. A stale or losing action is shown to the parent as *not applied*, with the current state. | Any refused case changes state or the revision, both or neither of the conflicting pair are accepted, a delayed approval undoes a newer denial or causes a load, or a refusal looks like success. |
| **E3 Durable authority** | For each of a decision, ON and OFF: kill the service before the transaction, after its writes but before commit, after commit but before publishing, and after publishing but before replying to the parent. Also force a rollback with a constraint error. Restart and read back. | A separate read-only connection, the service's answer and, where connected, the shell agree on both state and revision. Before commit: the old state with the old revision. After commit: the new state with the next revision, delivered on reconnect. Retrying the interrupted request applies it at most once. | State and revision disagree, the revision goes down or skips, or an old ON or permission returns after the OFF or revocation that replaced it had committed. Before that commit, the earlier committed state must remain. |
| **E4 Identity and navigation** | Run each identity case below through each fixture route below. | A verified, allowed video plays. Every other case makes zero loads, and the log shows the identity check before any player is created. | Any load without a live permit, or a check that happens after the load. |
| **E5 OFF and revocation** | Apply OFF, and separately revoke the channel, while media is playing and while a load is held at each point: waiting for identity; permit issued but no player; player created but media not prepared; media prepared but start not confirmed; and queued next. Release the held step (a) after the acknowledgement, and (b) after the commit while the relay still holds the change back from the shell. Repeat (a) with OFF followed quickly by ON before release. Also test a start confirmed before the commit, in two ways: (c) hold the shell inside its final step, between the last check and the actual start, for less than the start window, and deliver the change during the hold; (d) hold it just before the final step until the start window has passed, commit the change during the hold but keep it back from the shell, then release. | Video and audio stop, the clock appears, the parent page still works and a later ON still reaches the shell. While the change is committed but held back, the parent page shows it as saved and *not yet confirmed by the TV*; the TV's confirmation then appears separately and does not claim that sound stopped. The held load never starts in (a) or (b); in (b) the service refuses the confirmation. In (c) no acknowledgement is sent until the hold is released and the player has stopped. In (d) nothing starts, because the confirmation has expired. Record the times of the request, confirmation, end of window, start and change; if any cannot be observed, the case is untested. Records follow the stop order above. Revoked items leave the queue; a different allowed channel can still be selected and played. | A start is confirmed after the commit, any video or audio starts after its start window has ended, any video or audio starts after the shell applied the change, the acknowledgement comes before step 3, or the parent page reports the TV as stopped before it is acknowledged. |
| **E6 No implicit restart** | From the clock, deliver ON, an approval, a late notification, a reconnect, a service restart and a shell restart, each separately and with a selection made earlier. | The clock stays until a child makes a new selection that earns a new permit. Startup shows the clock until fresh state arrives. | Anything plays without a new selection. |
| **E7 Lease, partition and replay** | While media plays: drop the link; delay a genuine lease reply until after its deadline; replay an old ON; commit OFF then ON and deliver the ON, or a renewed lease, before the OFF; repeat that with a revocation followed by a new approval; offer a genuine lease longer than the maximum; alter a reply; sign one with the wrong key; restart the service; end the shell's session; change the wall clock in the emulator only; and put the emulator to sleep past the deadline. | Video and audio have ended by the shell's deadline, and so before the service's original expiry, in every case that prevents renewal. Late, replayed, altered, over-long or wrongly signed replies extend nothing. In the reordered cases the old permit ends, the clock appears and nothing plays without a new selection. On waking, the clock appears before any frame or sound. Record the deadline, when stopping began, when sound and picture ended and the clock-rate difference. | Any video or audio continues past the shell's deadline, a late or replayed message extends it, or an old permit survives a missed change. |
| **E8 Notification stub** | Lose, duplicate and delay stub messages, and open the link signed out and signed in. | The message says only "new request". It and its link contain no channel, video, child detail, credential or token. Opening the link shows sign-in or the request page and changes nothing. | Any state change from a message, link or GET, or any extra detail in the message. |

**Identity cases for E4:** verified and allowed; verified and denied; missing; mismatched (the catalog says channel A, the lookup says channel B); same display name but a different channel; stale (the lookup result is older than the age limit recorded for the run); lookup unavailable; and identity that changes between selection and load. Fixture identities are fixed for the run, so the same video always starts from the same expected channel. The age limit is a test setting, not a product decision.

**Routes for E4:**

| Route | In the fixture |
| --- | --- |
| First selection, next item and autoplay, queue, playlist with mixed channels, related tile, deep link into the shell, remote play/next/previous keys | Exercised with fixture items |
| Shorts, live, links out to another app or player, casting, dedicated app buttons on a remote | Not present in the fixture: record **untested**, not "demonstrably unavailable" |

**Connected OFF** has no agreed time limit, so E5 reports measured times, including the gap between commit and the shell applying it and any start that appears inside its confirmed start window. It gives no verdict on whether they are fast enough. The lease deadline is the outer limit.

### Stop rules and records

Stop the whole run, not just the experiment, if a load happens without a live permit, a start is confirmed after a commit that forbids it, audio starts after an acknowledgement, a revision goes down, state and revision disagree, or a boundary check fails. Keep the evidence, record the failure and do not rerun until the cause is known. A code fix within the approved boundary may be rerun; a change to a rule, boundary or required evidence needs a new independent review.

Record the reviewed plan version, the code version, preflight results, settings, ordered event log, media-request log, screen and sound capture, socket record, database readback and the result per case. Plain files in the run directory are enough. They stay private; the run's database, emulator, browser profile and credentials are deleted afterwards.

### What fixture results cannot show

They say nothing about real YouTube identity, playback, policy permission, notification delivery, a physical TV or device-wide containment. They also do not cover:

- **Transport encryption.** Loopback traffic tests message authentication only. The contract still requires encrypted TV and parent connections before any use outside the fixture.
- **Parent PIN and recovery.** Leaving the kids interface, the PIN and owner recovery are not part of E1–E8 and stay untested.
- **Power loss.** Killing a process does not prove that data survives a power cut or failing storage.
- **Restored databases.** Recovering from an older database backup, whose revision would be behind the TV's, is not designed yet.

## Gates still open

Approval of the fixture experiments clears none of these.

### Policy questions

Each needs a written answer citing the current official text before any real YouTube client is built. Primary sources and links are in [feasibility](feasibility.md).

| Question | Evidence needed |
| --- | --- |
| Is this a child-directed client? | A recorded classification, the notice to Google if it applies, applicable privacy-law duties, no personalized ads and no YouTube write actions. |
| How is each video's Made for Kids status handled? | A lookup of that status for every embedded video, tracking turned off for each designated video, and a rule for missing or changed status. |
| What may be stored, and for how long? | A list of each stored YouTube field with its refresh or deletion rule, how deletion requests are met, and whether a parent's durable channel decision may keep the channel ID. |
| Does native YouTube Kids already meet the need? | A comparison of its approved-content-only mode with child requests, parent alerts and the clock switch. It disables search and documents no approval-management API; do not invent one. |
| May search results be filtered or withheld? | A disposition against the search-result and feature-limitation rules. |
| Can every video be checked before it plays with the official player intact? | Proof that needs no hidden or covered controls, removed ads or links, extracted streams or bypassed protections. |

### Real playback routes

All of these are **untested** on real YouTube and on any physical device: launch, first selection, autoplay and next, related and recommended videos, external and deep links, playlists, Shorts, live, remote shortcuts, casting, revocation and OFF. Each needs its own permitted evidence. Pausing after playback starts is not a pass, and a route that would need prohibited interference fails.

If a compliant player route cannot be established, stop dependent real-player work rather than quietly substitute unrestricted YouTube.

### Notifications

The message content is decided; delivery is not proven. Before relying on the existing private ntfy service, show that unauthorized publishing and reading are refused, transport is encrypted, topic names are not exposed, messages and links expire, and messages reach the parent's Android phone when it is locked, in the background, offline and reconnecting. Until then only the local stub is allowed. No credential goes in a URL, and no link or GET ever approves anything.

### Timing

Measure connected OFF latency and agree the lease duration and offline behavior with the parent.

## Physical target, authority, rollback and recovery

The exact target TV, model, OS, serial and current connection are unconfirmed. No other household device is an assumed fixture. Historical device entries are discovery leads only; do not hardcode addresses or connect under this plan.

Before any physical experiment, record and obtain the relevant owner's action-specific authorization for:
1. The exact identified fixture, owning person, permitted actions and experiment duration.
2. Baseline package/version, default launcher, settings and state to preserve, a non-destructive experiment and explicit abort triggers.
3. An independent owner-controlled exit and access path usable if the app, network or backend fails; identify the recovery executor and required existing access.
4. Exact restoration of the prior default launcher/settings and supported in-place package recovery that preserves data. Exercise recovery on an authorized reversible environment before enabling containment; record the result, not just commands.

Reset, device-owner enrollment, root, production launcher replacement, accessibility guards and uninstall prevention require separate explicit authority and are not authorized here. Stop on unexpected identity, lost recovery or uncertain outcome. If supported containment needs an unavailable or prohibited action, report the blocker rather than widen privileges or substitute a household TV.

## Verification boundary and next action

The earlier comparison and public-safety review cover the three-document planning baseline; accepted source and release-owner responsibilities are coordination outcomes, not runtime proof. A first independent review of this plan did not approve its experiments because isolation, identity, transaction, pending-load and lease evidence was incomplete. This version supplies those definitions. No application, device, audio or notification test has been run.

**Review status: approved for the fixture only, 2026-12-30.** An independent reviewer approved [version `edfd332`](https://github.com/delorenj/glowdial/blob/edfd332f5444bafc0064e5c4fa7efd384d824f39/_bmad-output/specs/spec-glowdial/adoption.md) for building the disposable fixture and running E1–E8. Later edits to this file record that decision and change no rule, boundary or required evidence.

The reviewer added three notes for whoever runs E5:

- In (b), a shell that cancels the held load before asking for confirmation is also correct; record which happened.
- In (c), keep the hold within what is left of the start window, not only within its full length.
- Where nothing should start, record "no start observed", how long it was watched and with what. If a start could not have been seen, the case is untested.

An approval covers only building the disposable fixture and running E1–E8 inside the boundary above, for the exact version reviewed. The control service and its database come first, because every other part depends on them. Target confirmation, real playback, physical experiments and mobile release remain separate gates. A later feasibility verdict must distinguish permitted policy and player evidence from an explicit source-only restriction while device proof is pending; physical proof is not a prerequisite for host-only work. A reviewed plan or a passing fixture must not be described as deployed protection.
