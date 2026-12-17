# AU Bank website assistant – widget

An embeddable web component, `<au-assistant>`, that answers questions about AU Small Finance Bank using only the bank's
approved website content, with numbered sources and dates. One file, no dependencies, no build step.

Two ways to ask, from the same element:

| Mode | Tag | Looks like |
|---|---|---|
| Chat (default) | `<au-assistant>` | A round button at the bottom of the screen that opens a chat panel (full screen on phones) |
| Search bar | `<au-assistant mode="searchbar">` | A search box placed in the page; the answer opens below it, with "Continue in chat" |

Both on one page share the same conversation.

## Add it to a page

### Option A – script snippet (bank website, AEM, any HTML page)

```html
<script src="https://YOUR-API/widget/au-assistant.js" defer></script>

<!-- chat button -->
<au-assistant api-base="https://YOUR-API"></au-assistant>

<!-- search bar, wherever it is placed -->
<au-assistant mode="searchbar" api-base="https://YOUR-API"></au-assistant>
```

Add the two lines once to a page template (or through a tag manager) and every page gets the assistant.
Updating the file on the CDN updates every page.

### Option B – npm package (apps built with React, Angular, Vue …)

```bash
npm install @au-assistant/widget
```

```js
import "@au-assistant/widget";          // registers <au-assistant> in the browser
```

```jsx
// React
<au-assistant api-base="https://YOUR-API" mode="searchbar" language="hindi" />
```

```ts
// Angular: add CUSTOM_ELEMENTS_SCHEMA to the module/component that uses <au-assistant>
```

TypeScript types are included (`au-assistant.d.ts`): the element's methods, events and the answer shape.
Importing during server-side rendering (Next.js, Angular Universal) is safe: the element registers only in the browser.

The package is not published yet. To use it before then: `npm install /path/to/au-assistant/widget`
or `npm pack` in this folder and install the `.tgz`.

## Settings

| Attribute | Values | Default |
|---|---|---|
| `api-base` | Address of the assistant API; empty = same origin | `""` |
| `mode` | `chat` · `searchbar` | `chat` |
| `language` | Interface language: `english` · `hindi` · `hinglish` (answers follow the language the user writes in) | `english` |
| `position` | Chat button side: `right` · `left` | `right` |
| `primary-color` | Main colour, e.g. `#6d28d9` | purple |
| `open` | Start with the chat panel open | off |

The same settings as an object, before the script loads or any time later:

```html
<script>window.AU_ASSISTANT_CONFIG = { apiBase: "https://YOUR-API", language: "hindi", primaryColor: "#6d28d9" };</script>
```
```js
document.querySelector("au-assistant").configure({ position: "left" });
```

Interface text, suggested questions and guided journeys come from the API (`GET /v1/config?language=…`), so the bank
can change wording or journeys without a new widget release.

## JavaScript API

```js
const w = document.querySelector("au-assistant");
w.open();                         // open the chat panel (search bar: focus the box)
w.close();
w.ask("What are the FD rates for senior citizens?");
w.startJourney("lost_card");      // journeys: fd, savings, lost_card, loans (from /v1/config)
w.setLanguage("hindi");
w.newChat();                      // forget the conversation

w.addEventListener("au-answer", (e) => console.log(e.detail.status, e.detail.sources));
w.addEventListener("au-feedback", (e) => console.log(e.detail.helpful));
w.addEventListener("au-open", () => {});
w.addEventListener("au-close", () => {});
```

Events bubble and cross the shadow root, so the host page can listen on `document` (e.g. for its own analytics).

## What it does

- Streams progress ("Searching AU Bank's website…", "Checking numbers and dates…"); the answer is shown only after the
  server has checked its numbers and dates against the sources.
- Answers with tables, lists, `[1]` citations linked to the source pages, source dates (w.e.f. / checked on),
  call/apply buttons and suggested follow-up questions.
- Guided journeys: a few taps that end in a normal question (e.g. FD rates → Senior citizen → 2 years).
- 👍 / 👎 feedback with an optional comment.
- Keeps the conversation for the browser tab (sessionStorage), so moving to another page continues it.

## Accessibility

Lighthouse accessibility 100 (mobile and desktop) and 26/26 checks with the panel open (Dec 17).
Full keyboard use (Tab, Enter to send, Shift+Enter for a new line, Esc to close; focus returns to the button), visible
focus, screen-reader labels, one polite live region for progress and answers, `lang` set on Hindi/Hinglish text,
3:1+ contrast on controls, 44 px touch targets and 16 px inputs on phones, reduced motion respected.

## Security

- Shadow DOM: the host page's CSS does not change the widget and the widget's CSS does not leak out.
- Answers are rendered from a small Markdown subset **after** HTML-escaping: text from the model can never become
  markup or script. Links open only `https://` and `tel:` addresses, in a new tab with `noopener noreferrer`.
- The widget stores nothing but the conversation in the tab's sessionStorage (cleared when the tab closes);
  no cookies, no third-party requests. Personal data is masked by the API before anything is logged or stored.
- Content Security Policy for the host page: allow the script's origin in `script-src` and the API in `connect-src`.
  No `unsafe-eval` is needed. Styles live inside the shadow root.

## Browser support

Current Chrome, Edge, Firefox and Safari, iOS 15+ and Android 10+ (custom elements, shadow DOM, fetch streaming).

## Files

| File | What |
|---|---|
| `au-assistant.js` | The widget (≈ 37 KB, ≈ 11 KB gzipped) |
| `au-assistant.d.ts` | TypeScript types |
| `package.json` | npm package `@au-assistant/widget` |