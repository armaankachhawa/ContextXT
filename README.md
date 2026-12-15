# ContextXT

**by Armaan Kachhawa** · Chrome desktop · Manifest V3

Continue a conversation in a fresh chat. Choose a Gemini summary to carry decisions and next steps, or select full text to keep the wording of the captured messages.

<p>
  <img src="docs/setup.png" width="29%" alt="Connect your own API key">
  <img src="docs/review.png" width="29%" alt="Choose messages to include">
  <img src="docs/result.png" width="29%" alt="Review the capsule and select a new chat">
</p>

## Install

1. Download the extension ZIP or use **Code → Download ZIP** on GitHub. Extract it to a folder you plan to keep.
2. In desktop Chrome 116 or later, open `chrome://extensions`. Turn on **Developer mode** and choose **Load unpacked**.
3. Choose the inner **ContextXT** folder containing **manifest.json**. Pin ContextXT using Chrome’s Extensions menu.
4. Open a conversation and click the blue X icon. Choose **Get a key** to open [Google AI Studio](https://aistudio.google.com/apikey). Paste your own key in the panel, then choose **Connect Gemini**. You can also choose **Use full text without a key**.
5. Use **Settings** to change the model, connect a replacement key, or remove the current key. By default the key lasts for the current browser session. After restarting Chrome you can reconnect from Settings or during review.

There is no build step, backend, or npm dependency for the extension. Keep the extracted folder in place. After replacing a previous version’s files, press **Reload** on the extension card and refresh open chat tabs.

## Move a conversation

1. Open an existing ChatGPT, Claude or Gemini conversation. Wait for the answer to finish, expand important sections and choose **Capture chat**. Keep the chat visible while the reader checks for older messages. For other services, use **Paste a transcript**.
2. Compare the first and last turns and the count with the original. Review the name, edit text and uncheck anything private.
3. Choose **Create with Gemini** to send the reviewed text to Google, or **Use full text** to assemble the selected text on your device. Some long chats require multiple Gemini requests. Keep the panel open during generation.
4. Check names, numbers, corrections and next steps. Edit the capsule directly. **Keep** saves it in this Chrome profile. **Save .md** downloads a Markdown file. **Copy** works with other AI apps.
5. Choose a destination button, wait for the new tab to load, then choose **Insert into active chat**. Review the draft and send it yourself. The extension leaves an existing draft alone. If a website changes its editor, use **Copy** and paste manually.

Try [this example capsule](docs/example-capsule.md) and ask “What is the final budget, which stop did we drop, and what do we write next?” The expected answer is ₹6,500, Albert Hall Museum, and an invitation in Hindi.

## Scope and privacy

- The reader uses the active conversation’s page. It can miss older unloaded messages, collapsed sections, hidden branches and some code or media. Attachments, images, private system instructions and account memories do not move with the capsule. Upload needed files again in the destination.
- A summary can omit or distort details. Keep the full text when exact wording matters. Long drafts may exceed the destination’s input limit. If needed, save the Markdown and attach it in the new chat.
- Connecting checks the Google model list. The first preference is Gemini 3.8 Flash, then Gemini 4 Hydrogen, followed by supported Flash models. You can choose among available models. Listing a model does not prove your project has free quota or billing disabled. Consult [pricing](https://ai.google.dev/gemini-api/docs/pricing) and [usage](https://aistudio.google.com/usage). ContextXT does not silently switch models after a rejected request.
- Summarizing sends the reviewed title and selected message text directly to Google. Free-tier inputs and outputs may be used to improve Google products. Read [Google’s terms](https://ai.google.dev/gemini-api/terms). Inserting a draft exposes it to the destination site before you press Send. ContextXT has no telemetry or third-party relay.
- Common credentials are masked on a best-effort basis. Always check for private information. Use a dedicated restricted key, avoid sharing it and rotate exposed keys. The key is sent to Google in a request header. Browser storage is accessible to people with access to the browser profile. Persistent storage has no extra encryption. See [API key guidance](https://ai.google.dev/gemini-api/docs/api-key).
- The most recent capsule is cached for the session. Clear it from Settings. Kept capsules are separate. Use the bookshelf icon to reopen or delete a kept capsule. Browser storage has a size limit. Use Markdown for very large exports.

## Troubleshooting

| Symptom | What to do |
| --- | --- |
| Capture disabled | Activate the chat in the same Chrome window. Allow the extension access to the site, then refresh. |
| Missing messages | Expand the relevant content, scroll to earlier messages and recapture. Paste the transcript manually if needed. |
| Google rejects a key or model | Check project access, region and API restrictions. Reconnect to refresh the model list. |
| Quota reached | Check your AI Studio project. Wait, pick another available model, or use full text. |
| Insert blocked | Check for an existing draft or unfinished page load. Use Copy if the site has changed. |
| Toolbar icon does nothing | Check the version of Chrome, reload ContextXT in the Extensions page and reopen the chat. |

## For developers

- `ContextXT/worker.js` enables the toolbar side panel and restricts local storage to trusted extension contexts.
- `ContextXT/panel.*` runs the interface, review, session and local capsule storage. `icons.js` and `assets/` contain bundled SVGs and transparent PNGs. The 2.4-second loader supports reduced motion.
- `ContextXT/content.js` runs on demand in the isolated world of supported tabs. It reads the conversation or fills a draft. It never receives the API key.
- `ContextXT/gemini.js` lists eligible models, splits large inputs, summarizes and merges the results. It treats chat content as untrusted data.
- Permissions cover the side panel, extension storage, script injection, the three supported chat providers including the legacy ChatGPT hostname, and the Gemini API. No all-sites permission or clipboard read access is requested.

See [research notes](RESEARCH.md) and the [test report](TESTING.md). To distribute a release, zip **ContextXT/** alone. The included GitHub Actions workflow runs offline fixture tests and a full Chromium extension check, then uploads an installable ZIP as a workflow artifact. It does not publish a release or require any Gemini key.

### Loading animation

<img src="docs/loader.gif" width="148" alt="ContextXT loader playing a 2.4-second loop">
