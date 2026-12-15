# ContextXT design notes

A useful capsule lets a new assistant answer three questions. What did the user decide? What changed? What should happen next?

## What informed the design

| Reference | Observation | Design lesson |
| --- | --- | --- |
| [AI Chat Exporter · MIT · source](https://github.com/neomen/ai-chat-exporter/blob/main/content.js) | Per-site readers collect messages while scrolling through long threads. | A chat can remove old messages from the page as new ones appear. Keep successive views, reconcile overlaps by turn identity and preserve the original order. Two identical prompts can be separate turns. |
| [ChatGPT Markdown Exporter · MIT · source](https://github.com/lengjian624/chatgpt-md-exporter/blob/main/content.js) | The extractor distinguishes speakers and converts code and tables separately from prose. | Keep indentation and column boundaries. Exclude buttons and navigation from the text sent to a model. |
| [AI Chat Handoff · commercial extension](https://chromewebstore.google.com/detail/ai-chat-handoff/okfmibhnfnaolndoogjcmedldhbbhnmm) | Users can inspect and edit a draft before sending it. | Separate capture, review and submission. Preserve any draft already in the destination. |
| [Context Relay · product listing](https://chromewebstore.google.com/detail/context-relay-%E2%80%94-ai-chat-h/glkbkbclnmgmpoajcpdiidpnppfkjpai) | Its handoff separates prior decisions from work still to do. | Ask Gemini to retain the latest correction, exact constraints and unresolved questions. Distinguish suggestions from decisions. |

The repository review covered public code. Product comparisons rely on publishers’ descriptions. Their private implementations and performance were outside this review.

## Practical limits

A page reader can miss unloaded messages, collapsed content and inactive branches. Let the last answer finish, expand important sections and compare the first and last captured messages with the source. Reattach relevant files in the new chat. [OpenAI’s transfer guide](https://help.openai.com/en/articles/9106926-transfer-exported-conversations-between-chatgpt-accounts) explains the difference between providing a reference and moving account history.

Generating a capsule sends text to Google. Review sensitive material before using the [Gemini API](https://ai.google.dev/gemini-api/terms). Summaries can omit or alter details. Keep a transcript when precise wording matters.

## A quick acceptance test

Start with a budget of ₹8,000. In a later message, change it to ₹6,500, keep the same deadline and reject one proposed option. Transfer the capsule to a fresh chat and ask for the current budget, deadline and rejected option without repeating those facts. Check all three against the original messages. This catches stale decisions that a successful paste alone cannot detect.
