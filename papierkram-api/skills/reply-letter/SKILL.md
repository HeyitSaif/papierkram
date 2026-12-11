---
name: reply-letter
description: An office asks the user to send documents by a date. Fill a German cover letter from the template with the names, numbers and dates in the files, list what to enclose, and block it while something is missing.
metadata:
  requires: a request ("benötigen wir", "bitte senden Sie") and an open due date
  slots: to, to_address, from, from_address, reference_label, reference, their_date, subject, enclosures
  checks: reference_present, enclosures_found, due_in_future
  model: none
  outputs: copy, print, txt
  template: templates/unterlagen.de.txt
  priority: 3
---
# Reply letter: sending requested documents

Built by code in `papierkram/proactive.py` (`_letter_card`) from `templates/unterlagen.de.txt`.
The model writes no sentence of the letter: every word is the template or a value copied from the files.
The English `gloss` says what the letter does. Edit the template to change the wording; `POST /skills/reload`
picks it up without a restart.
