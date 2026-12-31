# YouTube rules research

Documentary checkpoint: 2026-12-30. **No supported end-to-end playback route established.** This is initial rules research, not completion of the player-feasibility gate, legal advice or permission to run a real-player experiment.

Scope: compare the same single-household channel-approval requirements across the native Kids experience, an official embedded player, and launching native YouTube. This shared comparison prevents any candidate from silently dropping requirements (`belsky-doctrine`). No new profiles, viewing timers or schedules are proposed.

## Decision so far

- **Initial selection has a plausible documented path:** fetch a video's current channel and audience metadata, apply local policy, and only then create the official player. This is an implementation inference from the Data API, not a tested result or policy approval.
- **Subsequent player-controlled navigation is the central blocker:** the documented IFrame events do not supply a cancellable before-play or before-navigation callback. Stopping after a `playing` event cannot establish that unverified playback never started. This does not prove that every possible official approach is impossible; it means the required guarantee is not established by the documented interface reviewed.
- **Native Kids is a partial baseline, not a drop-in implementation:** approved-content-only mode supports handpicked videos, channels and collections but disables search. The reviewed documentation does not establish the custom request/notification/clock workflow or a public approval-management API.
- Continue only already-approved synthetic fixture work. Do not build or advertise a real YouTube protection layer around an assumed navigation veto. A separate, independently reviewed real-player experiment boundary is still required before API or playback experiments.

## Sources and method

Three independent readers fetched official documentation for player controls, children/data duties, and native alternatives. The developer policies and video-resource fields were additionally rechecked during synthesis. The following pages were successfully fetched; no fetch failure was reported for this source set. Only public documentation was read: no Data API call, player load, sign-in, account change or device experiment was performed.

| Ref | Official source | Sections used |
| --- | --- | --- |
| S1 | [Developer Policies](https://developers.google.com/youtube/terms/developer-policies) | III.C.5–7 search/feature limitations; III.D.2 consent revocation; III.E.4 data; III.F.1 app UI; III.I.4–6 playback restrictions; III.J child-directed clients |
| S2 | [Required Minimum Functionality](https://developers.google.com/youtube/terms/required-minimum-functionality) | Embedded player, overlays/frames, viewport/autoplay, API-client identity and WebView guidance |
| S3 | [IFrame API reference](https://developers.google.com/youtube/iframe_api_reference) | Events, playback controls, errors, Android WebView Media Integrity |
| S4 | [Player parameters](https://developers.google.com/youtube/player_parameters) | `rel`, `autoplay`, `controls`, `disablekb`, `origin` |
| S5 | [Video resource](https://developers.google.com/youtube/v3/docs/videos) | `snippet.channelId`, `status.madeForKids`, `status.selfDeclaredMadeForKids`, `status.embeddable` |
| S6 | [videos.list](https://developers.google.com/youtube/v3/docs/videos/list) | ID queries and resource parts |
| S7 | [Made for Kids status guide](https://developers.google.com/youtube/data/guides/made_for_kids_status) | Per-video status lookup |
| S8 | [YouTube Kids parental controls](https://support.google.com/youtubekids/answer/6172308) | Approved content only; TV parent code |
| S9 | [Watch YouTube Kids on TV](https://support.google.com/youtubekids/answer/9618031?hl=en) | Child profile inside the YouTube TV app and account distinctions |
| S10 | [Supervised accounts FAQ](https://support.google.com/youtube/answer/10315824) | Content settings, Kids comparison, TV eligibility |
| S11 | [Embed videos and playlists](https://support.google.com/youtube/answer/171780?hl=en) | API terms applicability; privacy-enhanced mode |
| S12 | [Child-directed designation tools](https://support.google.com/policies/answer/9664901) | Website and app designation routes |
| S13 | [Developer policy guide](https://developers.google.com/youtube/terms/developer-policies-guide) | Restrictions/filtering without user knowledge or consent |

These are a dated documentation reading, not a promise that the linked pages will remain unchanged. Revalidate relevant clauses before an integration decision.

## Player rules and their limits

**Before creating a player.** S5 defines `snippet.channelId` as the upload channel's ID and explicitly notes that it can change over time, including reassignment to another channel. S6 documents lookup by video ID; S7 documents retrieving `status.madeForKids`. Inference: a client-controlled initial selection can be checked before creating its player. Missing, mismatched, stale, inaccessible or unverified results must stay unplayable. A successful lookup or `status.embeddable=true` does not guarantee playback; S5 says policies and third-party claims can still prevent embedding. None of this was exercised against the API.

**After creating a player.** S3's `onStateChange` reports the new state, including playing and buffering. Its documented event list has no cancellable pre-navigation or pre-play event. `onAutoplayBlocked` reports a browser restriction, not an application veto. `pauseVideo` and `stopVideo` are controls over the current video; reacting after it starts fails the pre-play requirement. No route-specific guarantees for Shorts, live, casting or target-TV behavior were established.

**Parameters are not enforcement.** S4 states that `rel=0` restricts related videos to the same channel rather than disabling them. That is relevant to whole-channel approval, but does not prove fresh identity validation, revocation handling or outbound containment. `autoplay=0` governs the initial video's automatic start, not every later transition. `controls=0` and `disablekb=1` have documented parameter effects but are not approval controls or permission to suppress player navigation to force compliance.

**Keep the official surface intact.** S1 prohibits disabling player links, interfering with ads, and modifying/building upon/blocking player functionality. S2 prohibits placing visual elements in front of or obscuring any part of an embedded player. A clock overlay over a loaded player conflicts with that rule. Stopping/removing the player and then showing a separate clock is a distinct candidate interaction, not automatically approved or categorically prohibited by this research. Its policy disposition remains open.

**Client identity and layout.** S2 requires HTTP Referer or the documented platform-specific identification mechanism, and a viewport of at least 200×200 pixels. Automatically initiated playback has visibility requirements, and only one player may autoplay at a time. S3 lists error 153 for missing identification. S4's `origin` guidance is not a substitute for meeting S2. WebView documentation does not by itself prove Android TV or casting support.

## Children, privacy and stored data

- **Client classification:** S1 III.J applies when a client, or part of it, targets children under applicable law. It requires applicable privacy-law compliance, notification to Google, no personalized advertising based on user activity, and no YouTube write actions by or encouraged through the child-directed client. S12 documents designation tools. This research does not determine legal classification, required consent or the exact website/app designation route for a future build. No blanket prior-written-permission rule for all child-directed clients was established.
- **Each embedded video's audience status:** S1 III.E.4.j and S7 require looking up Made for Kids status, turning off tracking for designated videos, and lawful player-related data collection. Use `status.madeForKids`; S5's `selfDeclaredMadeForKids` is a different field returned by `videos.list` only with channel-owner authorization. A failed lookup is not evidence that a video is not designated. A compliant, verified tracking configuration remains unestablished.
- **Privacy-enhanced embeds:** S11 describes non-personalized viewing/ads in privacy-enhanced mode and retains child-directed designation duties. It describes website embeds and WebView usage; applicability to the chosen app must be assessed. S1 III.E.4.i says the player shares some data on load and more on playback. Neither the privacy-enhanced domain nor autoplay-off alone proves that all required tracking is off.
- **Refresh/delete:** S1 III.E.4.c–f generally bounds other authorized data and limited non-authorized API data to 30 calendar days before refresh or deletion and requires reasonable consistency with current data. The longer-retention exceptions in III.E.4.b concern specified authorized Analytics, Reporting and statistics data, subject to their conditions; they are not a blanket exception for channel/video IDs. No such blanket ID exception was established in the reviewed text.
- **Parent intent versus API data:** conservatively treat API-returned IDs and metadata as API data. Track their origin and refresh/deletion rules separately from parent-authored decisions. An API-derived identifier does not become independent data merely by relabeling it. Whether and how a durable parent decision may retain its identifier remains a policy question; stale/deleted mappings must not authorize playback.
- **Deletion triggers differ:** S1 III.E.4.g requires applicable user-requested stored-user-data deletion as soon as possible and within seven calendar days. III.D.2 requires programmatic token revocation immediately when consent is revoked through the client, and deletion of affected authorized data within seven days; revocation through Google's security-settings page has a separate maximum 30-day deletion window and token-validity checks. Those OAuth obligations are conditional on introducing OAuth; no OAuth integration is proposed by this research.
- **Single-household use:** S11 says the API terms and developer policies apply to all access/use of the embedded player. No automatic private-household exemption was established. This is a terms observation, not a legal opinion about a particular household.

## Native baseline and filtering

S8 documents handpicked videos, channels and collections with search disabled. S9 documents selecting the Kids profile within the YouTube app on supported TVs/streaming devices/consoles. A combined supervised/Kids account can instead open the supervised account; S10 says supervised YouTube uses broader content settings, not the same approved-content-only boundary. Exact target compatibility and future-upload behavior for an approved native Kids channel were not established.

The TV parent code in S8 gates signed-out watching, access to older household accounts and account removal on that TV. It does not protect other signed-in devices or establish device-wide Home/Settings containment. The reviewed pages do not establish a public request/approval-management API, remote OFF-to-clock API, or integration of local SQLite decisions with native approvals. Absence from this review is not proof that no API could ever exist.

**Do not overstate the filtering prohibition.** S1 III.C.5 protects returned search-result content from modification/replacement. III.C.6–7 permits certain core feature limitations when the feature is not required by minimum functionality. Clients must explain why each limitation exists and make clear that YouTube did not impose it; that explanation should provide a mechanism to access the full feature. S13 prohibits restriction/filtering without user knowledge or consent. These are not blanket permission for parental filtering and not a categorical ban on all filtering. The exact parent-consent, child-facing search and full-feature/recovery interaction needs a written disposition consistent with all clauses.

## Candidate and route comparison

All live playback and physical target behavior below is **untested**. “Documented partial fit” means a source describes a feature, not that it has been demonstrated here.

| Requirement or route | Official custom embed | Native Kids approved-content-only | Launch native/supervised YouTube |
| --- | --- | --- | --- |
| Launch / initial selection | Metadata-before-player candidate; identity and playability untested | Documented handpicked content; target/account setup untested | No local allowlist enforcement established |
| Next / autoplay | No documented cancellable pre-play hook established | Native approved-content boundary described; per-route behavior untested | No local gate established |
| Related / recommendations | `rel=0` is same-channel only, not verification or a veto | Native boundary described; behavior untested | No local gate established |
| External / player / deep links | Intact links required; escape/interception guarantee unestablished | Parent code is limited; external paths untested | No local pre-play control established |
| Playlists | App-owned selections could be checked; player-driven transitions unproven | Handpicked content/collections documented; route untested | No local gate established |
| Shorts / live | Format behavior and pre-play guarantee unestablished | Availability and route-specific behavior unestablished | No local gate established |
| Remote shortcuts | Keyboard parameters are not TV remote containment | Target-specific behavior untested | Native-app launch does not contain the device |
| Casting | Receiver authority and control unestablished | Casting and receiver/account behavior untested | No local receiver guarantee established |
| Revocation | Local decisions possible; all player paths and in-flight starts untested | Manual approvals documented; immediate revocation timing untested | No local revocation control established |
| OFF / silent clock | Pause/stop methods documented; separate-clock policy and delivery/deadlines unresolved | No custom remote OFF/clock API established | No custom remote OFF/clock API established |
| Unknown request / parent alert | Local UI is a candidate; search/policy disposition still required | Search disabled; custom workflow/API unestablished | No approved-only request workflow established |
| Durable channel/future-upload approval | Local intent possible; metadata lifecycle unresolved | Channels documented; precise future-upload semantics unestablished | No equivalent local allowlist established |
| Parent settings / recovery | Host fixture does not prove TV recovery or device containment | Parent code has limited documented scope | Separate device/recovery proof required |

**Candidate disposition:** custom embed remains conditional because complete permitted pre-play control is unestablished. Native Kids is a documented partial alternative, not a product-scope replacement. Launching native YouTube is not a supported implementation of the local control contract on the evidence reviewed. No candidate has earned a full go, and no universal technical-impossibility conclusion has been reached.

## Official playback options — follow-up investigation

Documentary follow-up: 2026-12-30. Three researchers examined embed lifecycle, Android/TV/Cast, and specialized official offerings; a fourth independently checked the decisive claims against primary sources. The initial source set above remains applicable. Additional sources and documented limits are below. No player, video, API, account or device experiment ran, and no inquiry or audit form was submitted.

| Option | Official documentation and finding | Disposition for this contract |
| --- | --- | --- |
| Fresh single-video IFrame | [IFrame API, queueing functions and events](https://developers.google.com/youtube/iframe_api_reference): `cueVideoById` loads the thumbnail; `loadVideoById` loads and plays. `onApiChange` describes module changes, not a navigation veto. | Partial candidate for an initially verified selection. Verify before creating or cueing a player, not merely before `playVideo`. No complete pre-load gate for subsequent transitions established. |
| Legacy Android Player API | [Revision history, January 23, 2025](https://developers.google.com/youtube/terms/revision-history) says it was deprecated in 2023 and is no longer available. The [current Android overview](https://developers.google.com/youtube/android) points to the IFrame Player API. The former Android player and reference pages returned 404. | Retired option, not an alternative SDK to build around. No precise deprecation date within 2023 was established. |
| IFrame in Android WebView | [Minimum functionality, WebView type and API-client identity](https://developers.google.com/youtube/terms/required-minimum-functionality) requires an OS-provided WebView and appropriate client identification. [IFrame guidance](https://developers.google.com/youtube/iframe_api_reference) describes Android WebView Media Integrity. | Current Android integration candidate, not an independent enforcement mechanism or proof of support on the eventual TV. |
| Native app launch / TV input controls | [Android deep links](https://developer.android.com/training/app-links/create-deeplinks) describe intent routing; [TV input parental controls](https://developer.android.com/training/tv/tif/ui) describe rating checks within a TV input. | Neither establishes a third-party channel-authorization hook into YouTube's own subsequent selections. No local control contract established. |
| Cast | [Cast overview](https://developers.google.com/cast/docs/overview) describes receiver IDs and other senders joining and loading/queueing content. [Generic Web Receiver interception](https://developers.google.com/cast/docs/web_receiver/core_features) can reject a message by returning `null`, but its `LOAD` interceptor warning says queue data has already been applied; the SDK also supports preloading. | Generic message interception is not evidence of an authorized YouTube custom receiver, or policy authority over YouTube's receiver and all senders. Do not substitute a generic receiver or direct media URL for official YouTube playback. Generic preload behavior is not an observation of YouTube's receiver. |
| Native Kids approved-content-only | [Kids parental controls](https://support.google.com/youtubekids/answer/6172308?hl=en) describe handpicked content and search disabled; switching to this setting requires the Kids app. [Parent information, recommendations](https://support.google.com/youtubekids/answer/6130561?hl=en) says recommendations in this mode come only from approved content. | Stronger documented native approval baseline, still not a custom pre-load callback or the request/remote-clock workflow. Future-upload and revocation timing, account routes and target behavior remain untested. |
| Player for Education | [Official product guidance](https://support.google.com/youtube/answer/18481571?hl=en) describes one teacher-assigned video without recommendations, external links, end screens or ads, available on EdTech platforms that purchased and adopted it. [Creator guidance](https://support.google.com/youtube/answer/15503014?hl=en) describes educational partners licensing it. | A distinct official, narrower experience. Household-app eligibility, integration access, channel/future-upload approval and our OFF/freshness contract are unestablished. Its special player behavior is not permission to reproduce those restrictions in the standard player. No purchase or partner access assumed. |
| Workspace for Education | [Restricted-mode settings](https://support.google.com/edu/classroom/answer/6263784?hl=en) allow restricted **and** approved videos. [Approver guidance](https://support.google.com/edu/setup/answer/6208224?hl=en) describes organization-wide approved content and privileged approvers. | Not an exclusively parent-approved household allowlist or a documented local approval API. Setting-change guidance of up to 24 hours is not a guarantee about each content removal's timing. |

### Why the narrower embed is still only a partial candidate

1. **Cueing is not a no-preview hold.** The API explicitly loads a thumbnail for `cueVideoById`. `cuePlaylist` does not establish a no-preview guarantee. An unverified ID must stay outside both player creation and cueing.
2. **Playlist state can outlive its original approval.** `nextVideo` loads and plays the next entry; looping can wrap, and `setLoop` persists across loaded playlists. An initially verified queue is not evidence of continued authorization after revocation or an identity change.
3. **Duration settings are not authorization.** The API says `endSeconds` from an object-syntax cue is no longer effective after `seekTo`. Neither that setting nor the URL `end` parameter supplies a current-authority check.
4. **Whole-channel approval matters, but is not enough.** Same-channel related videos under `rel=0` fit the channel-wide intent better than an individual-video allowlist. They still do not establish fresh per-video identity, audience handling, OFF/revocation, or control over outbound paths. Do not reject the candidate merely because same-channel recommendations exist, and do not call them enforcement.
5. **Removal is a lifecycle method, not an approval ruling.** The API documents `stopVideo` stopping/cancelling loading and `destroy` removing the iframe. It gives no measured stop bound or guarantee about already-started media or previews. A separate clock after removal remains a policy question; no overlay or player suppression is proposed as a workaround.

### Decision and next step

**Decision:** retain an intact, single-video official IFrame in an OS-provided WebView as the only currently identified custom-app candidate worth further assessment, but **do not approve it for the full contract or start a real-player spike**. Native Kids remains the documented partial fallback for a separately chosen reduced workflow, not a silent scope change. The retired Android SDK, generic Cast receiver, education products and native app launch provide no established drop-in solution.

Alternatives considered were treating `rel=0`/cueing as sufficient, changing the product to native Kids, or using a specialized player without established eligibility. The chosen path preserves the same requirement comparison for every playback candidate (`belsky-doctrine`) and does not present partial behavior as protection (`it-behaves-like-it-looks`). No universal impossibility conclusion follows from this documentation review.

The next useful work is a **specific policy/integration clarification**, not another broad search or a synthetic demo offered as YouTube proof. The [developer policy guide](https://developers.google.com/youtube/terms/developer-policies-guide) directs uncertain use cases toward an API Compliance Audit; the [audit guidance](https://developers.google.com/youtube/data/guides/quota_and_compliance_audits) identifies that process. An application is not approval. No account/project setup, form submission, provider message or paid access is authorized here.

Draft questions, retained locally in source for review rather than sent:

- Is there an eligible documented integration that permits fresh channel/audience authorization before **every** video-specific player, preview and audio load, including player-selected related/next items, links and receiver transitions? Which API or integration agreement provides that decision point?
- For channel-wide parental approval, is an intact single-video embed with same-channel related content compatible with the intended parental filtering and required full-feature access? How should changed channel associations, failed lookups and channel revocation be handled without disabling required player behavior?
- Is stopping/removing the player for parent OFF and then showing a separate silent clock permissible, including when OFF races loading or an advertisement? What supported control boundary applies?
- What child-directed designation, per-video Made for Kids tracking configuration and data-retention treatment applies to the proposed app/WebView? Is any specialized official player available to this class of household app, and under what eligibility terms?

A favorable clarification would still need a separately reviewed experiment proposal naming the exact integration, client/OS, all ingress paths, instrumentation, versions, identity-failure cases, OFF/revocation races and abort conditions. Every route remains untested until that authorized evidence exists. An observed successful run alone cannot establish policy permission or a universal undocumented guarantee. The existing real-experiment hold and downstream feasibility gate remain in place.

Fetch limits: the additional linked official documents were successfully read by the research team; the two retired Android player documentation URLs returned 404. Those failures are recorded rather than interpreted alone as proof of retirement; the revision history supplies the affirmative retirement statement.

## Next decision and evidence needed

1. Seek a documented, permitted way to keep every player-controlled transition inside current channel authority without suppressing player surfaces. Identify whether a candidate actually has a pre-play decision point; do not substitute after-start stopping.
2. Resolve classification/designation, per-video audience/tracking, metadata lifecycle, search/feature limitation and separate-clock behavior in a traceable policy disposition. Do not send a provider inquiry, register an API project or alter accounts under this research checkpoint.
3. If a credible route remains, propose a separate exact real-player experiment boundary for independent review and authorization. It must identify client/OS, documented surfaces, every ingress above, identity failures, ad/embed refusal cases, OFF/revocation observations and abort criteria. Do not expand the approved synthetic E1–E8 boundary.
4. Keep the feasibility ticket open for its reproducible host/emulator evidence and independently assessed supported-candidate or explicit no-go result. Physical-device proof and release remain separate. Continue only permitted synthetic fixtures while these questions remain unresolved.
