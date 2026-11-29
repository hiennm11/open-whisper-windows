# Groq is the default backend, with a local fallback

The default backend sends each piece to Groq (`whisper-large-v3`). It gave 3.2% word error and about 2 s per sentence on the owner's Vietnamese test set. The local `turbo` model gave 4.8% at about 7 s. Local `large-v3` gave 3.2% at 10 to 15 s. The machine has no CUDA GPU.

We chose speed and precision over local audio. The voice of the user leaves the machine by default. `--backend local` keeps it on the machine.

The local model loads only when Groq fails because of the network, a bad key, or the quota. A failure costs a few seconds, not the text. The free tier limit applies to an organisation. A second key helps only when it belongs to another organisation.
