# Paste into herdr panes through its API, not with Ctrl+V

The owner runs OMP inside herdr inside WezTerm. In that setup the OS key events from Ctrl+V and pynput did not reach the herdr pane. The command `herdr pane send-text` did reach it.

When a herdr client is a child of the foreground window, the app sends the text with that command. Everywhere else it uses the clipboard and Ctrl+V.

The command keeps only the first line of multi-line text. Multi-line text does not work on that path. Do not remove the herdr path to simplify the code. Plain Ctrl+V looks correct and fails without an error there.
