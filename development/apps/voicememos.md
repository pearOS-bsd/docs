# Voice Memos (apps/voicememos, branch feature/voicememos)

Original: `/System/Applications/VoiceMemos.app`, `com.apple.VoiceMemos`, executable `VoiceMemos`, Mac Catalyst. Measured 2026-12-16 (it opens a "What's New in Voice Memos" sheet on first run: Spatial Audio, Studio Voice, Enhanced Sharing; Continue 83 x 36).

## Measured
* Window 1024 x 698 at (128,31), title "All Recordings"; toolbar: Sidebar button at (220,31) 48 x 52, search field 325 x 36 at the right; recordings pane 320 wide (128..448) with the "No Recordings" empty state (folder symbol, "Click the Record button to start a Voice Memo") and the Record button 42 x 42 (red) at the bottom centre; detail pane 703 wide; sidebar hidden at first.
* Menus: Voice Memos (About, Settings…, Reset Identifier…), File (Start New Recording, Done Editing, Duplicate, Rename…), Edit (Edit / Trim / Favorite / Enhance Recording, Skip Silence, Studio Voice ...), View (Show Sidebar), Controls (Play/Pause Recording, Jump Backward / Forward 15s), Window, Help.
* Data: `~/Library/Group Containers/group.com.apple.VoiceMemos.shared/Recordings/` (absent until the first recording; not measured with recordings: no microphone in the VM).

## Ours
AppKit window with the same geometry, empty state and menu titles; recordings are m4a files in that folder (AVAudioRecorder / AVAudioPlayer), titles read from `CloudRecordings.db` (ZCLOUDRECORDING) when present.

## Does not work / not verified
Recording and playback are written but not run (no microphone, no recordings in the VM); writing `CloudRecordings.db` (Core Data metadata not decoded), iCloud sync, trim, enhance, studio voice, What's New sheet, the Sidebar button sits at the right of the list pane.

## Verified
Built and run on the Mac VM, empty window compared with the original by screenshot and accessibility frames.

## Update 2026-12-17
The Sidebar button is now a title bar accessory next to the traffic lights, as in the original. Pictures retaken with the vGPU.

## Update 2026-12-17 (no fakes)
The sidebar now has only the row the original shows with no recordings ("All Recordings", read on the Mac VM); the invented Favorites and Recently Deleted rows are removed. The toolbar has a disabled New Folder button next to Sidebar, as the original (folders: not implemented). Recording and playback are written but have not been run (no microphone in the VM).
