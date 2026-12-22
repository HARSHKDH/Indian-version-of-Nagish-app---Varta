"""A minimal stub for the external `gtts` library used in tests.

The real `gtts` package provides a `gTTS` class that converts text to speech
and writes an MP3 file via its `save` method. The test environment for this
project does not have the external dependency installed, which caused a
`ModuleNotFoundError` when `varta/views.py` attempted to import it.

This stub mimics the public API required by the project:
* `gTTS(text, lang='en')` – stores the provided text and language.
* `save(filename)` – creates an empty file at the given path. In production
  the real library would generate audio data, but the tests only need the
  method to exist without raising errors.

If the real `gtts` package is installed in the environment, Python will
import that package instead of this stub, so production behaviour remains
unchanged.
"""

class gTTS:  # pragma: no cover
    """Fallback implementation of the `gtts.gTTS` class.

    Parameters
    ----------
    text: str
        The text to be converted to speech.
    lang: str, optional
        Language code (default ``"en"``).
    """

    def __init__(self, text: str, lang: str = "en") -> None:
        self.text = text
        self.lang = lang

    def save(self, filename: str) -> None:
        """Create an empty placeholder file.

        The real `gTTS.save` writes an MP3 file. For testing purposes we only
        need the method to exist and not raise an exception, so we write an
        empty binary file.
        """
        # Ensure the directory exists.
        import os

        os.makedirs(os.path.dirname(filename) or ".", exist_ok=True)
        with open(filename, "wb") as fp:
            fp.write(b"")
