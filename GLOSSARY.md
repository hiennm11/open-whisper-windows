# Open Whisper Windows

Push-to-talk voice input for Windows. The user holds a key, says words, and the text appears in the focused window.

## Language

**Utterance**:
The voice between the press and the release of a hotkey.
_Avoid_: Recording, clip, session

**Mode**:
A hotkey together with the language that it forces. F9 is auto-detect, F10 is Vietnamese, and F11 is English.
_Avoid_: Language option, profile

**Pause**:
A stretch of silence in an utterance that is long enough to end a piece. The limit is 1 second.
_Avoid_: Gap, break

**Piece**:
The part of an utterance between two pauses. The app transcribes it and pastes it on its own.
_Avoid_: Chunk, segment, fragment

**Streaming**:
The app pastes each piece when its text is ready, while the user still holds the hotkey.
_Avoid_: Live mode, real-time

**Backend**:
The service that turns a piece into text. Groq is the default. The local model is the other.
_Avoid_: Engine, provider

**Fallback**:
The local model. The app uses it when the Groq backend cannot do a request.
_Avoid_: Emergency copy, failover

**Target**:
The window or herdr pane that receives the pasted text.
_Avoid_: Destination, focus window

**Archive**:
The saved audio and transcript of each piece. The user keeps it to measure the precision of the model.
_Avoid_: History, log
