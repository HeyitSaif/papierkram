---
name: appointment-checklist
description: A letter invites the user to an appointment and lists documents to bring. Tick off what the brain already holds and say what is still missing.
metadata:
  requires: "Termin: <date>, <time>" and a numbered list after "Bitte bringen Sie" / "folgende Unterlagen"
  slots: date, time, place, organisation, fee
  checks: due_in_future, weekday_matches
  model: none
  outputs: ics, print
  priority: 2
---
# Appointment checklist

Built by code in `papierkram/proactive.py` (`_checklist_card`). Each listed document gets a state:

- `have`: a file in the brain matches (name or title), e.g. "Arbeitsvertrag" -> the employment contract
- `partial`: fewer than asked ("die letzten drei Gehaltsabrechnungen" -> 1 of 3)
- `bring`: an original only the user has (passport, ID card)
- `missing`: nothing matches; if another letter asks for the same thing (a passport photo), the card says so
