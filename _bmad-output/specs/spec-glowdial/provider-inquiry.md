# YouTube integration inquiry

**Status (2026-12-30): prepared, not submitted.** The owner approved sending the inquiry. The owner also approved the Issue Tracker terms, which are accepted, and a public post. The form still requires a person to complete its reCAPTCHA check before it can be created. No reply exists, and an answer there is general guidance, not approval.

**Channel:** [YouTube API Service on Google Issue Tracker](https://issuetracker.google.com/issues/new?component=186600&template=874803&title=Policy%20clarification%3A%20IFrame%20player%20in%20a%20parent-controlled%20TV%20app%20%28pre-load%20channel%20checks%2C%20related%20videos%2C%20parent%20OFF%29&description=This%20is%20a%20policy%20and%20integration%20clarification%20request%2C%20not%20a%20report%20of%20a%20failing%20API%20request.%0A%0ADescription%0A%0AI%20am%20planning%20an%20Android%20TV%20app%20for%20one%20household.%20It%20is%20not%20built%2C%20and%20there%20is%20no%20Google%20Cloud%20project%20or%20live%20client%20to%20audit%20yet.%20End%20users%3A%20one%20child%2C%20who%20watches%2C%20and%20that%20child%27s%20parent%2C%20who%20approves%20whole%20YouTube%20channels%20in%20advance%20and%20can%20turn%20viewing%20off.%20The%20restrictions%20would%20be%20set%20by%20the%20parent%20and%20shown%20openly%20in%20the%20app.%0A%0AThe%20candidate%20design%20is%20one%20official%20IFrame%20player%20in%20an%20Android%20WebView%2C%20with%20YouTube%20controls%2C%20branding%2C%20links%20and%20ads%20unmodified%20and%20nothing%20drawn%20over%20the%20player.%20Before%20creating%20the%20player%2C%20the%20app%20would%20call%20videos.list%20and%20check%20snippet.channelId%20against%20the%20approved%20channels%2C%20plus%20status.madeForKids.%0A%0AI%20have%20read%20the%20Developer%20Policies%2C%20the%20Required%20Minimum%20Functionality%2C%20the%20compliance%20guide%2C%20and%20the%20answers%20in%20issues%20581916703%20and%20598892416.%20These%20points%20remain%20unclear%3A%0A%0A1.%20Pre-load%20decision.%20When%20the%20player%20itself%20offers%20or%20starts%20another%20video%20%28related%20videos%2C%20end%20screen%2C%20next%20item%29%2C%20is%20there%20any%20documented%20callback%20that%20lets%20the%20app%20check%20that%20video%27s%20channel%20before%20its%20thumbnail%2C%20video%20or%20audio%20loads%3F%20If%20the%20IFrame%20API%20has%20none%2C%20does%20any%20other%20official%20player%20or%20agreement%20provide%20one%2C%20and%20is%20it%20open%20to%20a%20single-household%20app%3F%0A%0A2.%20Approved%20channels%20only.%20Is%20it%20permitted%20to%20decline%20to%20create%20a%20player%20for%20a%20video%20whose%20channel%20the%20parent%20has%20not%20approved%2C%20while%20leaving%20every%20created%20player%20unmodified%3F%20The%20compliance%20guide%20says%20not%20to%20block%20related-video%20links%20and%20not%20to%20restrict%20access%20to%20a%20video%2C%20but%20also%20refers%20to%20restricting%20content%20%22without%20their%20knowledge%20or%20consent%22.%20Does%20a%20parent%27s%20informed%20choice%20for%20their%20own%20child%20change%20how%20those%20rules%20apply%3F%20With%20rel%3D0%2C%20may%20the%20app%20remove%20the%20player%20if%20it%20moves%20to%20a%20video%20from%20an%20unapproved%20channel%2C%20or%20if%20the%20parent%20revokes%20the%20channel%3F%0A%0A3.%20Links%20leaving%20the%20player.%20The%20guide%20says%20links%20must%20open%20in%20the%20YouTube%20app%20or%20system%20browser.%20In%20a%20child%27s%20TV%20app%2C%20may%20the%20app%20ask%20for%20a%20parent%27s%20approval%20before%20opening%20them%2C%20or%20is%20that%20considered%20blocking%20a%20link%3F%0A%0A4.%20Parent%20OFF.%20May%20the%20app%20stop%20and%20remove%20the%20whole%20player%20when%20the%20parent%20turns%20viewing%20off%2C%20including%20while%20a%20video%20is%20loading%20or%20an%20ad%20is%20playing%2C%20and%20then%20show%20a%20separate%20clock%20screen%20that%20contains%20no%20YouTube%20content%3F%0A%0A5.%20Made%20for%20Kids.%20Issue%20581916703%20describes%20the%20Play%20target-audience%20declaration%20and%20youtube-nocookie.com.%20Does%20that%20guidance%20also%20apply%20to%20this%20design%2C%20and%20is%20anything%20further%20required%20for%20each%20video%20where%20status.madeForKids%20is%20true%3F%0A%0AAPI%20request%20with%20parameters%20used%0A%0ANot%20applicable.%20No%20API%20request%20has%20been%20made.%0A%0AResult%0A%0ANot%20applicable.%0A%0AExpected%20result%0A%0AGeneral%20guidance%20on%20which%20of%20these%20behaviors%20the%20published%20policies%20permit%2C%20and%20the%20documented%20control%20point%20for%20question%201%20if%20one%20exists.%20If%20this%20is%20the%20wrong%20channel%2C%20please%20point%20me%20to%20the%20right%20one.%20I%20understand%20that%20answers%20here%20are%20not%20formal%20approval.%0A%0AIs%20it%20100%25%20reproducible%3F%0A%0ANot%20applicable.%0A%0AReproducible%20API%20explorer%20link%0A%0ANot%20applicable.) (opens the form with the text below filled in; it does not submit).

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
