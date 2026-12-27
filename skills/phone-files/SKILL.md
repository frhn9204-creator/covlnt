---
name: "phone-files"
description: "Search and work with files synced from Farhan's phone (D:\PhoneMirror). Use when he asks for files/photos/downloads from his phone, e.g. 'find that pdf from my phone'."
---

# Phone file mirror (Syncthing)

Farhan's phone folders sync two-way into `D:\PhoneMirror\<folder-name>\` via Syncthing.
Treat this tree as read-mostly: files here originate on the phone. To deliver a file TO
the phone, drop it into `D:\PhoneMirror\<folder-name>\` — it appears on the phone within
seconds while Syncthing is running.

## How to use

1. List what's available: `find "D:/PhoneMirror" -type f` (or `ls` per folder).
2. Search: `find "D:/PhoneMirror" -iname "*<term>*"` — filenames first.
3. Content search (text/code): `grep -ril "<term>" "D:/PhoneMirror" --include="*.<ext>"`.
4. Never delete from this tree without asking — deleting propagates to the phone.
5. Media folders (DCIM/Camera) can be large: use targeted find/grep, not full reads.

## Sync status

Syncthing GUI API: http://127.0.0.1:8384 (API key in
`D:\open claw\syncthing\home\config.xml`). Folder state: GET /rest/db/phone-mirror.
Syncthing autostarts with Windows (Startup\Syncthing.lnk).
