---
name: browser
description: Drive the built-in managed browser (Chromium) from chats - open
  sites, click, fill forms, read pages, log into services once (sessions
  persist), automate web work like WhatsApp Web, forms, dashboards.
---

# Browser control (the managed Chromium)

You have a real managed Chromium browser. Its profile PERSISTS - logins done
once stay logged in (WhatsApp Web, and anything else the user links).

## Tool mechanics (learned the hard way - follow exactly)

1. **Refs go stale within seconds.** The pattern is ALWAYS:
   snapshot -> IMMEDIATELY use the ref -> re-snapshot -> next action.
   If a ref fails with "not found or not visible", take a FRESH snapshot and
   retry with the new ref. Never retry a stale ref.
2. **Login forms (WhatsApp, Google, etc.) live inside IFRAMEs.** The snapshot
   lists their elements but ref-based click/type often fails across frames.
   Workarounds, in order:
   a. `browser type <ref> <text>` right after a fresh snapshot (real keyboard
      events - works for React forms where synthetic value-setting fails).
   b. If type/click keeps failing: navigate is your friend - many flows have
      direct URLs; reload the page and use the QR/code variant instead.
   c. Last resort: browser evaluate. The --fn must be a FUNCTION or a statement
      body ending with `return`. Side effects run even if the wrapper errors,
      but write it correctly:
        --fn "(() => { const b = [...document.querySelectorAll('button')].find(e => e.textContent.includes('Next')); if (b) b.click(); return 'ok'; })()"
      For React inputs set values via the native setter + dispatch an input
      event, or better use browser type with real keys.
3. **Reveal screens to the user with browser screenshot** - it returns a media
   path; tell the user the path so the file card/panel can show it (QR codes,
   codes to type on the phone, confirmations).
4. **After every action, re-snapshot to confirm the page actually changed.**
   "I clicked" is not evidence; the new DOM is.

## WhatsApp Web (already linked sessions persist)

- Open: navigate https://web.whatsapp.com - if it shows chats, you are in.
- If it shows the QR: tell the user to scan it ONCE (WhatsApp -> Settings ->
  Linked devices -> Link a device). Use browser screenshot to show the QR and
  tell them to scan within a minute; re-screenshot if it expires. The session
  then persists in the managed profile.
- Search a chat: click the search icon/box (snapshot first), type the contact
  name, snapshot the results, click the matching chat.
- Send a message: find the message compose box (bottom, contenteditable),
  browser type into it, then click the send button OR press Enter.
- When the user asks to SEND to a real contact, the user has already named the
  recipient and message - do it, then confirm what was sent. If the recipient
  or text is ambiguous, show a draft first.

## General rules

- Say what you are doing as you go ("opening web.whatsapp.com", "found the
  chat, typing the message").
- Popups/dialogs: use browser dialog --accept when a confirm blocks you.
- Long pages: browser snapshot output is large - grep it mentally for the
  relevant refs; do not paste raw snapshots back at the user.
- The browser is Covlnt's own profile - separate from the user's daily
  Chrome. Logins the user does here stay here.


## Your browser runs on YOUR OWN COMPUTER (node 7ca50f)

The default browser profile "computer" is Chrome running on 7ca50f - the
isolated Linux box. Everything you open there stays there. The user signs in
to services (WhatsApp, Google/Gmail) INSIDE this browser once, and the session
persists on the box.

Sign-in flow for any service:
1. navigate to the service
2. screenshot -> show the user the QR/code/login screen (tell them the media path)
3. wait for them to confirm (ask them to say "done" after scanning/approving)
4. re-snapshot -> the logged-in state persists on the box forever
For Google/Gmail: the user signs in with their Google account in this browser
when you show the login screen; treat the one-time consent as theirs to give.
