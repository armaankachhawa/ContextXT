// Injected on demand in Chrome's ISOLATED world. No network or account APIs.
(() => {
  "use strict";
  const providers = new Map([
    ["chatgpt.com", "ChatGPT"],
    ["chat.openai.com", "ChatGPT"],
    ["claude.ai", "Claude"],
    ["gemini.google.com", "Gemini"],
  ]);
  const site = providers.get(location.hostname);
  const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
  const all = (root, selector) => Array.from(root.querySelectorAll(selector));
  function visible(el) {
    if (el.closest("[hidden],[inert],[aria-hidden=true],dialog:not([open])")) return false;
    if (el.checkVisibility({ visibilityProperty: true, opacityProperty: true })) return true;
    // A display:contents wrapper has no box of its own, but its children can render.
    return getComputedStyle(el).display === "contents" && Array.from(el.children).some(visible);
  }
  const skip =
    "button,script,style,svg,template,noscript,iframe,textarea,select,input,nav," +
    "[hidden],[aria-hidden=true],.sr-only,[role=toolbar],[role=tooltip],[role=button]," +
    '[data-testid="message-actions"],.katex-html,.cm-gutters,thinking-overlay';
  const attachment = "File contents and media are excluded. Reattach relevant files in the new chat.";
  function checkSite() {
    if (!site || location.protocol !== "https:")
      throw new Error("Open ChatGPT, Claude, or Gemini in this tab.");
  }

  // Preserve useful structure without collecting button labels, media URLs or HTML.
  function render(node, warnings) {
    if (node.nodeType === Node.TEXT_NODE) return node.data;
    if (node.nodeType !== Node.ELEMENT_NODE || node.matches(skip)) return "";
    if (node.style.display === "none" || node.style.visibility === "hidden") return "";
    const tag = node.tagName;
    if (tag === "BR") return "\n";
    if (tag === "HR") return "\n---\n";
    if (node.matches("img,video,audio,canvas")) {
      warnings.add(attachment);
      return "[Media" + (node.alt ? " · " + node.alt : "") + "]";
    }
    if (node.matches(".katex,math")) {
      const math = node.querySelector('annotation[encoding="application/x-tex"]');
      if (math) return "$" + math.textContent + "$";
    }
    if (tag === "PRE" || node.matches(".cm-editor")) {
      const code = node.querySelector("code");
      const lines = all(node, ".cm-line");
      if (node.querySelector(".cm-gap"))
        warnings.add("A code panel may contain unrendered lines. Check the transcript.");
      const body =
        node.getAttribute("data-markdown-copy-text") ||
        (lines.length
          ? lines.map((line) => line.textContent).join("\n")
          : code?.textContent || node.innerText);
      const language = code?.className.match(/language-([\w+#.-]+)/)?.[1] || "";
      const fenceLength = (body.match(/\x60+/g) || []).reduce((n, m) => Math.max(n, m.length + 1), 3);
      const fence = String.fromCharCode(96).repeat(fenceLength);
      return "\n" + fence + language + "\n" + body.replace(/\n$/, "") + "\n" + fence + "\n";
    }
    if (node.dataset.markdownCopyText) return "\n" + node.dataset.markdownCopyText + "\n";
    if (tag === "TABLE") {
      const rows = Array.from(node.rows, (row) =>
        Array.from(row.cells, (cell) =>
          render(cell, warnings).trim().replace(/\n/g, " ").replaceAll("|", "\\|"),
        ),
      );
      if (rows.length && rows[0].length)
        rows.splice(
          1,
          0,
          rows[0].map(() => "---"),
        );
      return "\n" + rows.map((row) => "| " + row.join(" | ") + " |").join("\n") + "\n";
    }
    const body = Array.from(node.childNodes, (child) => render(child, warnings)).join("");
    if (tag === "A" && /^https?:$/.test(node.protocol) && body.trim() !== node.href)
      return "[" + (body.trim() || "Link") + "](" + node.href + ")";
    if (tag === "CODE") return "\x60" + body + "\x60";
    if (/^H[1-6]$/.test(tag)) return "\n" + "#".repeat(+tag[1]) + " " + body + "\n";
    if (tag === "LI") {
      const list = node.parentElement;
      const prefix =
        list.tagName === "OL" ? list.start + Array.from(list.children).indexOf(node) + ". " : "- ";
      return prefix + body.trim().replace(/\n/g, "\n  ") + "\n";
    }
    if (tag === "BLOCKQUOTE") return "\n> " + body.trim().replace(/\n/g, "\n> ") + "\n";
    if (tag === "UL" || tag === "OL") return "\n" + body;
    if (/^(P|ARTICLE|DIV|SECTION)$/.test(tag) && body && !body.endsWith("\n")) return body + "\n";
    return body;
  }

  const shell = '[data-turn="user"],[data-turn="assistant"],li[data-message-role]';
  const gptUser =
    '[data-content-search-unit-key$=":user"],[data-chatgpt-search-unit-key$=":user"],' +
    '[data-user-message-bubble=true],[data-message-author-role="user"],[data-turn="user"],li[data-message-role="user"]';
  const gptAssistant =
    '[data-content-search-unit-key$=":assistant"],[data-chatgpt-search-unit-key$=":assistant"],' +
    '[data-message-author-role="assistant"],[data-turn="assistant"],li[data-message-role="assistant"]';
  function findThread() {
    const main = document.querySelector("main") || document;
    if (site === "ChatGPT")
      return (
        all(
          main,
          "ol[data-conversation-transcript],[data-app-action-timeline-scroll][role=region]",
        ).find(visible) || main
      );
    if (site === "Claude") return main.querySelector("[role=feed]") || main;
    return main;
  }
  function rows(root) {
    let user, bot;
    if (site === "ChatGPT") {
      user = gptUser;
      bot = gptAssistant;
    } else if (site === "Claude") {
      user = '[data-testid="user-message"],[data-testid="user-human-turn"]';
      bot = root.querySelector('[data-testid="assistant-message"]')
        ? '[data-testid="assistant-message"]'
        : "div.font-claude-response";
    } else {
      user = "user-query";
      bot = "model-response";
    }
    const selector = user + "," + bot;
    return all(root, selector)
      .filter((node) => !node.parentElement.closest(selector) && visible(node))
      .map((node) => ({ node, role: node.matches(user) ? "user" : "assistant" }));
  }
  function read({ node, role }, warnings) {
    if (site === "ChatGPT" && node.matches("li[data-message-role]")) {
      // This layout includes attribution, actions and sign-in prompts as
      // siblings of the message, all inside the same ordered-list item.
      const prompt = node.querySelector("[data-submit-message-animation-target]");
      const parts =
        role === "user" && prompt
          ? [prompt]
          : all(
              node,
              ":scope > div:not([data-message-attribution],[data-assistant-message-actions],[data-message-actions],[data-octane-hydrate-id],[data-conversation-content-end])",
            );
      return parts
        .filter(visible)
        .map((part) => render(part, warnings).trim())
        .filter(Boolean)
        .join("\n\n");
    }
    if (
      node.querySelector(
        'img,video,.file-preview-container,[data-testid*="attachment"],[data-testid*="file-"]',
      )
    )
      warnings.add(attachment);
    let parts = [];
    if (site === "ChatGPT") {
      if (role === "user") {
        const text = node.querySelector(
          '[data-testid="collapsible-user-message-content"],[data-user-message-bubble=true],.whitespace-pre-wrap',
        );
        if (text) parts.push(text);
      } else {
        parts = all(node, '.markdown,[class*="MarkdownRoot-"]');
      }
      if (!parts.length) parts = all(node, '[data-message-author-role="' + role + '"]');
    } else if (site === "Gemini") {
      if (role === "user") {
        const lines = all(node, ".query-text-line");
        if (lines.length)
          return lines
            .map((line) => line.textContent.trimEnd())
            .join("\n")
            .trim();
        parts = all(node, ".query-text");
      } else {
        const selected = node.querySelector(".presented-response-container") || node;
        parts = all(selected, "message-content");
        if (!parts.length) parts = all(selected, ".markdown");
        if (!parts.length) parts = [selected];
      }
    } else if (role === "assistant") {
      parts = all(node, ".prose,.standard-markdown");
    }
    if (!parts.length) parts.push(node);
    return parts
      .filter((part) => !parts.some((other) => other !== part && other.contains(part)) && visible(part))
      .map((part) => render(part, warnings).trim())
      .filter(Boolean)
      .join("\n\n");
  }
  function rowKey({ node, role }) {
    const turn = node.closest("[data-turn-key]");
    const claudeRow = node.closest("[data-index]");
    const id =
      node.dataset.turnId ||
      node.dataset.messageId ||
      node
        .getAttribute("data-chatgpt-search-message-ids")
        ?.trim()
        .split(/[\s,]+/)[0] ||
      node.querySelector("[data-message-id]")?.dataset.messageId ||
      turn?.dataset.turnKey ||
      claudeRow?.dataset.index ||
      node.closest(".conversation-container")?.id ||
      node.dataset.testid?.match(/^conversation-turn-\d+$/)?.[0] ||
      node.id;
    return id ? role + ":" + id : node;
  }
  function scrollArea(node) {
    for (let el = node.parentElement; el; el = el.parentElement) {
      if (
        /auto|scroll|overlay/.test(getComputedStyle(el).overflowY) &&
        el.scrollHeight > el.clientHeight + 1
      )
        return el;
    }
    return document.scrollingElement;
  }
  async function capture() {
    checkSite();
    const url = location.href;
    const root = findThread();
    const initial = rows(root);
    if (!initial.length)
      throw new Error("No messages found. Open a conversation and wait for it to load.");
    if (
      all(
        document,
        '[data-testid="stop-button"],[data-testid="stop-response"],[data-perf-row-streaming="true"],li[data-message-role="assistant"][data-assistant-content-started]:not([data-message-complete])',
      ).some(visible)
    )
      throw new Error("A reply is still being written. Try again when it finishes.");

    const warnings = new Set();
    const area = scrollArea(initial[0].node);
    const start = area.scrollTop;
    const height = area.scrollHeight;
    const maxScroll = () => area.scrollHeight - area.clientHeight;
    const scroll = (top) => area.scrollTo({ top, behavior: "instant" });
    const stopAt = performance.now() + 60000;
    const records = new Map();
    const sequence = [];
    const indices = new Set();
    let expected = 0;
    let shifted = false;
    let virtual = !!root.querySelector(
      "[data-turn-key],[data-index],[data-measured-turn],li[data-message-role]",
    );
    let previous = new Set();
    let skipped = false;
    // Retain previously mounted rows. Insert each batch beside an overlapping
    // row, keeping repeated identical prompts distinct by identity, not text.
    function sample(up) {
      if (url !== location.href || !root.isConnected)
        throw new Error("The chat changed. Reopen it and try again.");
      const current = rows(root);
      const keys = current.map(rowKey);
      const active = new Set(keys);
      if (keys.length && previous.size && !keys.some((key) => previous.has(key))) skipped = true;
      if (keys.length && [...previous].some((key) => !active.has(key))) virtual = true;
      if (keys.length) previous = active;
      let pos = keys.findIndex((key) => records.has(key));
      let cursor = pos < 0 ? (up ? 0 : sequence.length) : sequence.indexOf(keys[pos]);
      for (let i = 0; i < current.length; i++) {
        const row = current[i],
          key = keys[i];
        if (!records.has(key)) {
          sequence.splice(cursor, 0, key);
          records.set(key, null);
          const index = row.node.closest("[data-index]");
          if (index) {
            indices.add(+index.dataset.index);
            expected = Math.max(expected, Number(index.getAttribute("aria-setsize")) || 0);
          }
        } else if (sequence[cursor] !== key) cursor = sequence.indexOf(key);
        cursor++;
        if (records.get(key)) continue;
        const text = read(row, warnings);
        if (text) records.set(key, { role: row.role, text });
        else if (row.node.matches(shell)) virtual = true;
      }
    }
    sample(false);
    try {
      if (maxScroll() > 1) {
        shifted = true;
        // Start at the newest message, then move upward with overlap. Some
        // apps prepend older pages only after spending a second at the top.
        scroll(maxScroll());
        await wait(130);
        sample(false);
        let quietSince = 0,
          lastHeight = 0,
          lastCount = 0;
        while (performance.now() < stopAt) {
          const top = area.scrollTop;
          if (top > 1 || lastHeight !== area.scrollHeight || lastCount !== sequence.length) {
            quietSince = performance.now();
            lastHeight = area.scrollHeight;
            lastCount = sequence.length;
          } else if (performance.now() - quietSince > 1550) break;
          const distance = virtual ? Math.max(1, area.clientHeight * 0.78) : top;
          scroll(Math.max(0, top - distance));
          await wait(top > 1 ? 85 : 155);
          sample(true);
        }
        // In older ChatGPT layouts all shells exist at once. Revisit
        // individual empty shells that a fast scroll may have passed.
        if (site === "ChatGPT" && sequence.some((key) => !records.get(key))) {
          for (const row of rows(root)) {
            if (performance.now() >= stopAt) break;
            if (!records.get(rowKey(row)) && row.node.isConnected && row.node.matches(shell)) {
              row.node.scrollIntoView({ block: "center", behavior: "instant" });
              await wait(350);
              sample(false);
            }
          }
        }
      }
    } finally {
      if (shifted && url === location.href && area.isConnected)
        scroll(start + Math.max(0, area.scrollHeight - height));
    }
    const messages = sequence.map((key) => records.get(key)).filter(Boolean);
    if (!messages.length)
      throw new Error("No readable text found. Open a text conversation and try again.");
    const missing = sequence.length - messages.length;
    if (missing) warnings.add(missing + " message(s) had no readable text.");
    if (
      indices.size &&
      (indices.size < expected || indices.size < Math.max(...indices) - Math.min(...indices) + 1)
    )
      skipped = true;
    if (
      skipped ||
      performance.now() >= stopAt ||
      messages[0].role !== "user" ||
      (site === "Claude" && virtual)
    )
      warnings.add(
        "Some messages may be missing. Check the first and last messages and the count before continuing.",
      );
    const title = document.title
      .replace(
        /^(?:ChatGPT|Claude|Google Gemini)\s*[-–—|]\s*|\s*[-–—|]\s*(?:ChatGPT|Claude|Google Gemini)$/gi,
        "",
      )
      .trim();
    return { title: title || site, site, messages, warnings: [...warnings] };
  }

  function editor() {
    const selectors = {
      ChatGPT:
        '#prompt-textarea,textarea#mobile-composer-prompt,textarea[name="prompt-textarea"],[data-composer-markdown][contenteditable],footer .ProseMirror[contenteditable],form .ProseMirror[contenteditable=true]',
      Claude:
        '[data-testid="chat-input"][contenteditable=true],fieldset .ProseMirror[contenteditable=true],div.tiptap.ProseMirror[contenteditable=true]',
      Gemini: "rich-textarea [contenteditable=true],.ql-editor[contenteditable=true]",
    };
    return all(document, selectors[site]).find(
      (el) =>
        visible(el) &&
        el.getClientRects().length &&
        !el.closest("[data-turn-key],[data-message-author-role],[data-turn]") &&
        !el.matches(":disabled,[readonly],[aria-disabled=true]") &&
        (el.isContentEditable || el instanceof HTMLTextAreaElement),
    );
  }
  async function insert(text) {
    checkSite();
    if (typeof text !== "string" || !text.trim()) throw new Error("This capsule is empty.");
    const input = editor();
    if (!input)
      throw new Error("No editable chat box found. Open a new chat or copy and paste the capsule.");
    const plain = input instanceof HTMLTextAreaElement;
    const value = () => (plain ? input.value : input.innerText);
    const compact = (str) => str.replace(/[\s\u200b\ufeff]/g, "");
    function guard() {
      if (compact(value()) || input.querySelector("img,[contenteditable=false],video"))
        throw new Error("Your draft is untouched. Clear the chat box or open a new chat first.");
    }
    guard();
    input.focus();
    guard();
    if (plain) {
      // Use the native setter to notify controlled textareas (e.g. React).
      Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, "value").set.call(input, text);
      input.dispatchEvent(
        new InputEvent("input", { bubbles: true, inputType: "insertText", data: text }),
      );
    } else {
      const selection = window.getSelection();
      selection.selectAllChildren(input);
      selection.collapseToStart();
      // Let rich editors update their own state through a plain-text paste.
      const data = new DataTransfer();
      data.setData("text/plain", text);
      const unhandled = input.dispatchEvent(
        new ClipboardEvent("paste", { bubbles: true, cancelable: true, clipboardData: data }),
      );
      if (unhandled && !compact(value()) && input === document.activeElement)
        document.execCommand("insertText", false, text);
    }
    await wait(180);
    if (!input.isConnected || compact(value()) !== compact(text))
      throw new Error("Could not verify the entire draft. Check the chat box and use Copy if needed.");
    return { ok: true };
  }

  globalThis.ContextXT = Object.freeze({ capture, insert });
})();
