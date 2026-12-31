# YouTube integration inquiry

**Status: submitted 2026-12-31 as [issue 601794933](https://issuetracker.google.com/issues/601794933).** No reply had been posted when this was recorded. An answer there is general guidance, not approval, and does not authorize a real-player experiment.

**Channel:** YouTube API Service on the public Google Issue Tracker.

## Why this channel

- Google lists the tracker under [support for YouTube developers](https://developers.google.com/youtube/resources). In [issue 581916703](https://issuetracker.google.com/issues/581916703), Google staff said it reaches the correct team for API compliance and integration questions that do not fit the audit form.
- The [audit form](https://support.google.com/youtube/contact/yt_api_form) requires a Google Cloud project number, a privacy policy URL and screenshots of an existing client. Glowdial has none of these. In [issue 598892416](https://issuetracker.google.com/issues/598892416), Google staff said no separate intake exists for voluntary pre-implementation reviews of IFrame-only integrations.

## Related answers already published

These are staff replies to other developers. They are not rulings on Glowdial.

- **581916703 (2026-11-05), a child-directed Android TV app:** the Play Console target-audience declaration is sufficient to notify Google, and sideloaded development has no separate YouTube form. Staff described `youtube-nocookie.com` as the way to turn off tracking for Made for Kids embeds.
- **598892416 (2026-12-22):** nothing may be drawn over any part of the player, even briefly. Content fully outside the player satisfies that overlay rule.

## Title

Policy clarification: IFrame player in a parent-controlled TV app (pre-load channel checks, related videos, parent OFF)

## Text

```text
This is a policy and integration clarification request, not a report of a failing API request.

Description

I am planning an Android TV app for one household. It is not built, and there is no Google Cloud project or live client to audit yet. End users: one child, who watches, and that child's parent, who approves whole YouTube channels in advance and can turn viewing off. The restrictions would be set by the parent and shown openly in the app.

The candidate design is one official IFrame player in an Android WebView, with YouTube controls, branding, links and ads unmodified and nothing drawn over the player. Before creating the player, the app would call videos.list and check snippet.channelId against the approved channels, plus status.madeForKids.

I have read the Developer Policies, the Required Minimum Functionality, the compliance guide, and the answers in issues 581916703 and 598892416. These points remain unclear:

1. Pre-load decision. When the player itself offers or starts another video (related videos, end screen, next item), is there any documented callback that lets the app check that video's channel before its thumbnail, video or audio loads? If the IFrame API has none, does any other official player or agreement provide one, and is it open to a single-household app?

2. Approved channels only. Is it permitted to decline to create a player for a video whose channel the parent has not approved, while leaving every created player unmodified? The compliance guide says not to block related-video links and not to restrict access to a video, but also refers to restricting content "without their knowledge or consent". Does a parent's informed choice for their own child change how those rules apply? With rel=0, may the app remove the player if it moves to a video from an unapproved channel, or if the parent revokes the channel?

3. Links leaving the player. The guide says links must open in the YouTube app or system browser. In a child's TV app, may the app ask for a parent's approval before opening them, or is that considered blocking a link?

4. Parent OFF. May the app stop and remove the whole player when the parent turns viewing off, including while a video is loading or an ad is playing, and then show a separate clock screen that contains no YouTube content?

5. Made for Kids. Issue 581916703 describes the Play target-audience declaration and youtube-nocookie.com. Does that guidance also apply to this design, and is anything further required for each video where status.madeForKids is true?

API request with parameters used

Not applicable. No API request has been made.

Result

Not applicable.

Expected result

General guidance on which of these behaviors the published policies permit, and the documented control point for question 1 if one exists. If this is the wrong channel, please point me to the right one. I understand that answers here are not formal approval.

Is it 100% reproducible?

Not applicable.

Reproducible API explorer link

Not applicable.
```
