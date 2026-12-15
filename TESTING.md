# ContextXT 1.0.0 test report

## Live conversation transfer

A test conversation in ChatGPT planned a Jaipur photo walk. The organizer changed the budget from ₹8,000 to ₹6,500, removed Albert Hall Museum and asked for a Hindi invitation next. The extension’s Gemini module was run separately in Node with the four visible messages. It listed the key’s available models and generated [this capsule](docs/example-capsule.md) using Gemini 3.8 Flash. The API response does not establish whether this project was billed.

The capsule was pasted manually into a fresh ChatGPT conversation. A follow-up question supplied none of the answers. All three answers matched the corrected brief.

| Check | Observed answer |
| --- | --- |
| Final budget | ₹6,500 |
| Dropped stop | Albert Hall Museum |
| Next task | Write the Hindi invitation for Blue Hour |

[Source chat capture](docs/source-chat.jpg) · [Destination recall capture](docs/recall.jpg)

The accompanying video combines live ChatGPT screen captures with a separate replay of the extension panel using the same sample transcript and recorded Gemini output. Its labels distinguish the two. The recording is edited, with pauses shortened and reading time added.

## Automated checks

| Check | Result here |
| --- | --- |
| Node client unit tests | 9 passed with mocked Google responses, including long multilingual input, cancellation, errors and masking |
| Chromium DOM tests | 8 groups passed with local page fixtures, including the observed ChatGPT list layout, earlier layouts, partial rendering, scroll restoration, rich editors, Claude and Gemini |
| Chromium panel test | Passed with mock Chrome APIs and model responses, including widths of 320 and 396 pixels, selection, saving, export and draft safety |
| Native unpacked extension | Unverified. The available headless browser did not start the MV3 worker. The live browser blocked its extensions page. A separate full Chromium test is included. |
| Live Claude and Gemini web interfaces | Untested. The live Gemini API check was separate. |

## Run the checks

Use Node 22.12+ and Python 3.10+ in the repository root. The scripts use synthetic data and require no API key.

```sh
node --test tests/gemini.test.mjs
python -m pip install playwright
python -m playwright install chromium
python tests/extract.py
python tests/panel.py
python tests/unpacked.py
```

The last test needs full Chromium with extension support. It loads the extension from disk with a temporary browser profile, checks the worker, opens the extension panel in a test tab, and transfers text between two intercepted ChatGPT pages. It checks that a nonempty composer remains untouched and no form is submitted. It does not validate toolbar clicks or live websites.

For a final manual check, load the unpacked folder in Chrome. Use the sample case above, check the first and last messages, verify the destination draft before sending, then ask the recall question. Refresh the extension, test a saved capsule, remove the key, and confirm that full text still works.
