# Header and library spacing correction

The full-screen page showed the framework's separate top bar and three-dot menu above CueRove's own navigation. Style injection also occupied an otherwise empty layout element. These combined with stacked library actions and a repeated section label made the content appear unnecessarily far down the page.

## Changes

- Hide the framework header so CueRove has a single visible navigation row.
- Load the static stylesheet with `st.html(Path(...))`; the installed framework routes style-only content outside the visible layout, avoiding the blank element left by the previous Markdown injection.
- Reduce top padding and the navigation's trailing spacing.
- Place Index library and Index settings beside the title in one aligned row.
- Remove the duplicate all-caps Source Library label above the cards.

## Browser checks

At 1920×1080, the custom navigation begins at 16 pixels from the top, compared with approximately 53 pixels before. Checks passed at 1920×1080, 1366×768 and 390×844. The one-video desktop library has no vertical overflow at the two desktop sizes, and none of the three checked sizes has horizontal page overflow. Larger libraries and smaller screens still scroll when their content requires it.

The whole-box file picker, import, menu dismissal, indexing, search navigation and return to Sources passed in the running browser. No application exception was displayed. This is a presentation/layout change; recognition processing and model revisions were not changed. The existing user session was not deliberately reset by restarting the service.

![Corrected full-screen library](header-spacing-desktop.png)

GitHub remains untouched.
