# Voice Memos

Source: `apps/voicememos`. Original `com.apple.VoiceMemos`, 1024 x 698 window "All Recordings".

Recordings are m4a files in `~/Library/Group Containers/group.com.apple.VoiceMemos.shared/Recordings/`; titles are read from `CloudRecordings.db` (`ZCLOUDRECORDING`). Ours has the window, empty state and menus.

Recording and playback are written but never run (no microphone). Missing: writing the database, sync, folders, trim, enhance.
