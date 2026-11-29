# Worked example: guiding without image access

Fictional. Not real photos, and not a template. The point: the agent never sees a single image. The user looks at the photos in their own gallery app and answers; the agent asks questions, offers recommendations with reasons, and keeps the log.

Setting: about 300 photos from one month, a small album, quick path.

## Session 1
- Agent: what should this album help you remember, in one sentence? User: "how funny she was at this age." Logged as the intent.
- Agent asks the user to scroll and set aside what clearly does not belong, screenshots and accidental frames, using the gallery app's own tools. 300 become 210. Nothing is deleted; the album is only a selection.
- Agent: does any photo already jump out as a must? The user names three by file name. Logged as anchors.
- The user is called away. The agent writes the session state: dropping pass done, 210 candidates, 3 anchors, next step is grouping.

## Session 2, days later
- The agent opens by reading the state back: where the work stopped, what is open, what the next step is. The user confirms, and only then does the work continue.
- The agent asks the user to describe what they see: "what happens between 14:00 and 15:30 on the 12th?" User: "park, then ice cream." Two groups, not one: the place and activity changed.
- Inside the park group there are nine near-identical swings photos. Instead of nine separate questions, the agent offers one batch: "keep the one where she laughs and the one mid-jump, the rest become alternates. Agree?" The user keeps the laughing one, but swaps the jump for one with Grandpa in the background. One short exchange settled nine photos.
- A photo of her asleep in the car belongs to no event. The agent places it directly in the sequence after the park instead of inventing an "end of the day" event.

## Closing
- The final selection goes into the log: 24 ordered IDs, grouped as park, ice cream, and two standalone moments; a suggested spread for the anchors; one open decision, the cover photo, left to the user with no deadline.

Throughout, the photos stay where they are. The agent's whole job is the questions, the recommendations with reasons, and the log.
