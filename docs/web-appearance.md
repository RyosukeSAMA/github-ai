# Web workspace appearance

The 2026-10-30 Web update adds a complete painted temple to the workspace and
fixes the unused area below its input. API configuration, chat data and
provider/model behavior are unchanged.

## Layout

The header, optional update banner, scrolling conversation and composer have
explicit grid areas. Hiding the banner no longer moves the composer into the
flexible conversation row. The input retains its natural height at the bottom;
only the conversation scrolls. A bounded grid column and a wrapping small-screen
toolbar keep input controls inside the viewport.

New conversations place a lighter welcome group over the foreground courtyard,
leaving the complete temple visible above it on taller viewports, without an
opaque outer card. The existing role controls and prompt examples remain available. Selecting an
example only fills a draft; it does not send a task.

## Artwork

The locally bundled `temple-fresco-day-v2.png` and `temple-fresco-night-v2.png` are
a matched pair of original fresco/oil paintings. Foreground marble colonnades
frame a complete temple with a triangular pediment, continuous front column
rhythm, sanctuary doorway and broad stairs. Morning ivory/gold light accompanies
the light theme; muted indigo and silver-blue moonlight accompany the dark theme.
The original PNGs are 1448×1086, approximately 2.3 MB and 2.4 MB.
See [artwork provenance and final generation prompts](web-artwork.md).

An opaque work-area base removes the previous engineering grid. A soft reading
wash preserves the quiet center. The artwork continuously covers the available
area, keeping the temple centered when a side panel opens or the viewport
narrows. The decorative CSS layer cannot receive pointer events or alter grid placement.

The temple is more visible on a new chat and fades during conversations. Both
light and dark themes are supported. Reduced-motion preferences disable the
fade transition. Existing settings, workspace panels, message/code surfaces,
attachments, slash commands and prompt enhancement retain their behavior.

## Screenshots

The eight-role welcome screens were captured from a running Web server in a fresh workspace.
The layout suite uses simulated replies for conversation tests. No private chats or paid requests
were used for the screenshots.

- [Dark new conversation](images/pantheon-web-temple-v2-dark.png)
- [Light new conversation](images/pantheon-web-temple-v2-light.png)
- [Settings beside the conversation](images/pantheon-web-temple-v2-settings.png)
- [Small-screen layout](images/pantheon-web-temple-v2-mobile.png)
- [Iris and the separate file reader](images/pantheon-media.jpg)

## Verification

The eight-role layout includes a two-column council on small screens. Sending a message
keeps the workspace drawer closed on narrow screens so the reply and composer stay accessible.
The layout tests cover 1440 × 1000, 1024 × 768 and 390 × 844 viewports,
both themes, update banners, chat scrolling and composer placement. The
media tests cover separate saves, role-specific feedback and cancellation.
Provider responses are simulated. The screenshots show the running UI.

To reproduce the Web checks with the Playwright browser installed, run
`python -m pytest e2e --browser chromium`. The layout tests save screenshots
under `dist/web-temple-v2-evidence/`. The [role documentation tests](../tests/test_role_docs.py)
check both README galleries and the CLI roster against the built-in roles.
