Some thoughts, and tasks


Update docs
Perform a full review of the code
Some words do not give english translations
Can you explain the data sources? their structure, etc.
Add phrases into the flashcard
What is the structure of the freedicts?
What is the Total cards value? is that all cards that I have seen?

Use textual
    can have different views
        exploring the data
        viewing frequencies
        checking for similar words
        checking conjugations/variations
        example phrases

Core design is currently nice, I like how the user is immediately placed into a flashcard.

Move language direction into the session info bar
Bring session info out of app code

Really want to improve the context stuff. Maybe use the subtitles data instead? More conversational, and includes translations. Want to be able to explore how that word is used in context. Think how this might be possible? Show word and context, all in Greek, then "Reveal" shows the translations for all?

Bring in the corpus
Do the full frequency analysis
I like the added context from corpus idea.
Can we include some translation service? Opus MT? and then we can start doing phrase or context translation?
Python Typing?

I've found this - https://opus.nlpl.eu/sample/el&en/OpenSubtitles&v2024/sample. Data on GR -> EN sentences/phrases. So could potentially add some example uses for each word flashcard with translations. Might add a bit more effectiveness to the word flashcards

Data needs to go into sqlite, not in files.
Word grouping, word Frequency grouping: Words like "λόγος" and "λόγου" would group better
cli mode? so users can add something to their .bashrc that shows next 1/3/5 words to be tested on.
Which design pattern has been used for managing the data model and the UI?
First time, pulls the freedicts, generates the jsons, downloads corpus. all interactively.
Check alignment with the py-fsrs package docs.
Thoughts behind UI choices?
Document - docstrings
Tests - FULL. Include data analysis.
How can I easily see all the words I have seen, and any statistics on them, and when I will next be tested on them.
The translations appear with no space between words.
WHich SR algo is being used?
