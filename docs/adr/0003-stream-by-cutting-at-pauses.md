# Stream by cutting at pauses, never by time

Streaming cuts an utterance at pauses of 1 s and pastes each piece once. We rejected a fixed time interval. We also rejected a re-send of the audio that gets longer.

A 2 s interval makes 30 requests each minute, and the limit is 20. A re-send makes the total audio grow with the square of the length. Whisper also cuts words incorrectly at an arbitrary point.

The app cannot edit text that it already pasted. So it never shows a draft to correct later. It only fixes a new piece. It removes the final ellipsis. It lowers the first letter after an unfinished piece.

The 1 s limit comes from one 25 s recording. A pause of 0.7 s cut a sentence in two. Pauses of 1.0 s and 1.5 s did not. Treat 1 s as a starting point.
